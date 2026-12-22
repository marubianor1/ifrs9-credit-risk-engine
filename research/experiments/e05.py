"""First-entry competing-risk comparison on longitudinal mortgage histories."""

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

if __package__:
    from . import evidence
else:
    import evidence


def histories(db, cfg):
    """Last fully observed month before the first gap, exit or administrative cutoff."""
    return db.execute(
        """
        WITH raw AS (
            SELECT loan_id,period, min(period) OVER w AS start_date,
                row_number() OVER (w ORDER BY period)-1 AS step,
                CASE WHEN delinquency_months>=3 OR current_loan_delinquency_status='RA'
                        OR zero_balance_code IN ('02','03','09') THEN 1
                     WHEN zero_balance_code='01' THEN 2
                     WHEN nullif(zero_balance_code,'') IS NOT NULL THEN 3 ELSE 0 END AS cause
            FROM monthly WHERE hash(loan_id,?)%100 < ? AND period<=?
            WINDOW w AS (PARTITION BY loan_id)
        ), continuous AS (
            SELECT *,date_diff('month',start_date,period) AS t FROM raw
            WHERE date_diff('month',start_date,period)=step AND step<=?
        ), last_row AS (
            SELECT loan_id,start_date,coalesce(min(t) FILTER(WHERE cause>0),max(t)) AS stop,
                   coalesce(first(cause ORDER BY t) FILTER(WHERE cause>0),0) AS event
            FROM continuous GROUP BY 1,2 HAVING min(cause) FILTER(WHERE t=0)=0
        )
        SELECT loan_id,start_date,stop,case when event=3 then 0 else event end AS event,
               original_credit_score AS score, original_ltv AS ltv, original_dti AS dti
        FROM last_row JOIN static USING(loan_id) ORDER BY loan_id
    """,
        [cfg["seed"], cfg["percent"], pd.Timestamp(cfg["cutoff"]).date(), cfg["months"]],
    ).df()


def samples(frame, cfg):
    end = frame.start_date + pd.DateOffset(months=cfg["months"])
    train = frame[end <= pd.Timestamp(cfg["fit_cutoff"])]
    test = frame[
        frame.start_date.dt.year.between(cfg["first_test_year"], cfg["last_test_year"])
        & (end <= pd.Timestamp(cfg["cutoff"]))
    ]
    assert train.start_date.max() + pd.DateOffset(months=cfg["months"]) < test.start_date.min()
    return train, test


def hazards(train, test, cfg):
    """Fit grouped person-month likelihoods on exact counts of binned profiles."""
    cols = ["score", "ltv", "dti"]
    med = train[cols].median()

    def profiles(g):
        return np.floor(g[cols].fillna(med).to_numpy(dtype=float) / [25, 10, 10]) - [28, 8, 3]

    x = profiles(train)
    z = profiles(test)
    duration = train.stop.to_numpy(dtype=int)
    cause = train.event.to_numpy(dtype=int)
    bins = np.array([3, 6, 12, 18, 24, 30])
    time = np.eye(len(bins) + 1)[np.searchsorted(bins, np.arange(1, cfg["months"] + 1))]
    counts = []
    for i, t in enumerate(time, 1):
        risk = duration >= i
        y = np.where(duration[risk] == i, cause[risk], 0)
        cells, w = np.unique(np.column_stack([x[risk], y]), axis=0, return_counts=True)
        counts.append(np.column_stack([cells[:, :3], np.tile(t, (len(w), 1)), cells[:, 3], w]))
    data = np.vstack(counts)
    models = []
    for y in [data[:, -2] == 1, data[:, -2]]:
        models.append(
            LogisticRegression(max_iter=800, random_state=cfg["seed"], tol=1e-9).fit(
                data[:, :-2], y, sample_weight=data[:, -1]
            )
        )
    default, competing = [], []
    for t in time:
        design = np.column_stack([z, np.tile(t, (len(z), 1))])
        default.append(models[0].predict_proba(design)[:, 1])
        competing.append(models[1].predict_proba(design)[:, 1:])
    return np.array(default), np.array(competing)


def incidence(d, p):
    survival = np.cumprod(1 - d - p, axis=0)
    prior = np.vstack([np.ones_like(survival[:1]), survival[:-1]])
    return np.cumsum(prior * d, axis=0), np.cumsum(prior * p, axis=0), survival


def weights(stop, event, h):
    """IPCW with censoring after events in each observed month including month zero."""
    survival = 1.0
    result = np.zeros(len(stop))
    for i in range(h):
        exits = (stop == i) & (event > 0)
        result[exits] = 1 / survival
        remaining = (stop > i).sum()
        censored = ((stop == i) & (event == 0)).sum()
        if not remaining:
            if censored:
                raise ValueError("No follow-up support")
            break
        survival *= remaining / (remaining + censored)
    result[stop >= h] = 1 / survival
    return result


def evaluate(train, test, cfg):
    d, both = hazards(train, test, cfg)
    cif, prep, surv = incidence(both[:, :, 0], both[:, :, 1])
    assert np.allclose(cif + prep + surv, 1)
    annual = ((train.stop <= 12) & (train.event == 1)).mean()
    naive = 1 - (1 - annual) ** (np.arange(1, len(d) + 1) / 12)
    predictions = {
        "naive_12m": np.broadcast_to(naive[:, None], d.shape),
        "logistic_hazard": 1 - np.cumprod(1 - d, axis=0),
        "competing": cif,
    }
    rows, summary = [], []
    years = test.start_date.dt.year.to_numpy()
    for year in np.unique(years):
        mask = years == year
        stop = test.stop.to_numpy()[mask]
        event = test.event.to_numpy()[mask]
        for h in range(1, len(d) + 1):
            w = weights(stop, event, h)
            y = (event == 1) & (stop <= h)
            paid = (event == 2) & (stop <= h)
            summary.append(
                dict(
                    cohort=year,
                    month=h,
                    n=len(y),
                    at_risk=(stop >= h).sum(),
                    defaults=y.sum(),
                    prepayments=paid.sum(),
                    censored=((event == 0) & (stop < h)).sum(),
                    observed_default=np.average(y, weights=w),
                    observed_prepay=np.average(paid, weights=w),
                    predicted_prepay=prep[h - 1, mask].mean(),
                    active=surv[h - 1, mask].mean(),
                )
            )
            for model, p in predictions.items():
                pred = p[h - 1, mask]
                rows.append(
                    dict(
                        cohort=year,
                        month=h,
                        model=model,
                        n=len(y),
                        observed=np.average(y, weights=w),
                        predicted=pred.mean(),
                        brier=np.average((pred - y) ** 2, weights=w),
                    )
                )
    detail = pd.DataFrame(rows)
    pooled = []
    for (h, model), g in detail.groupby(["month", "model"]):
        pooled.append(
            dict(
                cohort="pooled",
                month=h,
                model=model,
                n=g.n.sum(),
                **{k: np.average(g[k], weights=g.n) for k in ["predicted", "observed", "brier"]},
            )
        )
    output = pd.concat([detail, pd.DataFrame(pooled)], ignore_index=True)
    output["bias"] = output.predicted - output.observed
    output["oe"] = output.observed / output.predicted
    return output, pd.DataFrame(summary)


def figure(table):
    g = table[table.cohort == "pooled"]
    lines = [
        ("Observed", g[g.model == "competing"].observed, "#132c45"),
        ("Naive", g[g.model == "naive_12m"].predicted, "#bc4d21"),
        ("Logistic hazard", g[g.model == "logistic_hazard"].predicted, "#684ea5"),
        ("Competing risks", g[g.model == "competing"].predicted, "#00776b"),
    ]
    top = max(s.max() for _, s, _ in lines) * 1.1
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 475">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" font-size="15" fill="#132c45">',
        '<text x="30" y="35" font-size="23">Default incidence · 2021–22</text>',
    ]
    for i in range(5):
        y = 400 - 72 * i
        parts.append(f'<path d="M85 {y}H860" stroke="#d3dde5"/>')
        parts.append(f'<text x="20" y="{y+5}">{top*i/4:.2%}</text>')
    for j, (name, s, color) in enumerate(lines):
        points = " ".join(f"{85+i*775/len(s):.2f},{400-288*v/top:.2f}" for i, v in enumerate(s, 1))
        parts.append(f'<text x="{85+j*192}" y="76" fill="{color}">{name}</text>')
        parts.append(
            f'<polyline points="85,400 {points}" fill="none" stroke="{color}" '
            f'stroke-width="2.5" stroke-dasharray="{[0,6,3,0][j]}"/>'
        )
    for i in range(4):
        parts.append(f'<text x="{80+i*775/3}" y="425">{i*12}</text>')
    return "\n".join(parts + ['<text x="370" y="460">Months since entry</text></g></svg>'])


def study(cfg):
    with duckdb.connect(config=evidence.DB) as db:
        for name in ("monthly", "static"):
            db.read_parquet(cfg[name]).create_view(name)
        frame = histories(db, cfg)
    train, test = samples(frame, cfg)
    with threadpool_limits(limits=1):
        output, summary = evaluate(train, test, cfg)
    files = [p for key in ("monthly", "static") for p in sorted(Path().glob(cfg[key]))]
    return (
        {"lifetime_pd_comparison": output, "competing_risks_summary": summary},
        ("survival_curves", figure(output)),
        files,
        dict(train=len(train), test=len(test), sklearn=sklearn.__version__),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
