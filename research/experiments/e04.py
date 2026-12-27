"""Purged behavioural PD benchmark using a stable loan subsample."""

import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import sklearn
from scipy.special import logit
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import partial_dependence, permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import SplineTransformer, StandardScaler
from threadpoolctl import threadpool_limits

if __package__:
    from . import e02, evidence
else:
    import e02
    import evidence


def split(frame, cfg):
    maturity = frame.as_of_date + pd.DateOffset(months=12)
    origin = pd.Timestamp(cfg["origin"])
    train = frame[(frame.split != "OOT") & (maturity <= origin)]
    test = frame[
        (frame.split == "OOT")
        & (frame.as_of_date >= origin)
        & (maturity <= pd.Timestamp(cfg["cutoff"]))
    ]
    return train, test


def load(cfg):
    with duckdb.connect(config=evidence.DB) as db:
        for name in ("monthly", "static", "source"):
            db.read_parquet(cfg[name]).create_view(name)
        db.execute(
            """
            CREATE TEMP TABLE sampled AS SELECT loan_id,as_of_date,split,target FROM source
            WHERE hash(loan_id,?) % 100 < ?
        """,
            [cfg["seed"], cfg["percent"]],
        )
        fields = ",".join(cfg["features"])
        frame = db.sql(f"""
            SELECT loan_id,as_of_date,split,target,{fields}
            FROM sampled JOIN monthly USING(loan_id,as_of_date)
            JOIN static USING(loan_id,vintage_year)
            ORDER BY as_of_date,loan_id
        """).df()
        assert len(frame) == db.sql("SELECT count(*) FROM sampled").fetchone()[0]
        assert not frame.duplicated(["loan_id", "as_of_date"]).any()
        return frame


def models(cfg):
    return dict(
        logistic=make_pipeline(
            SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=500)
        ),
        spline_logistic=make_pipeline(
            SimpleImputer(strategy="median"),
            SplineTransformer(n_knots=cfg["knots"], include_bias=False),
            LogisticRegression(max_iter=500),
        ),
        histogram_boosting=make_pipeline(
            SimpleImputer(strategy="median"),
            HistGradientBoostingClassifier(
                random_state=cfg["seed"],
                early_stopping=False,
                max_iter=cfg["iterations"],
                max_leaf_nodes=cfg["leaves"],
                min_samples_leaf=150,
                learning_rate=0.06,
                l2_regularization=5,
            ),
        ),
    )


def interval(d, ids):
    scores = pd.Series(d - d.mean()).groupby(np.asarray(ids)).sum() / len(d)
    n = len(scores)
    half = 1.96 * np.sqrt(n / (n - 1) * (scores**2).sum())
    return d.mean(), d.mean() - half, d.mean() + half


def distribution(p, edges):
    h = np.histogram(p, bins=edges)[0] + 0.5
    return h / h.sum()


def metrics(y, p, base, ids, ref, edges):
    auc = roc_auc_score(y, p)
    a, b = e02.fit(logit(p), y, np.ones(len(y)))
    share = distribution(p, edges)
    row = dict(
        n=len(y),
        loans=len(np.unique(ids)),
        positives=y.sum(),
        observed=y.mean(),
        predicted=p.mean(),
        auroc=auc,
        pr_auc=average_precision_score(y, p),
        gini=2 * auc - 1,
        calibration_intercept=a,
        calibration_slope=b,
        oe=y.mean() / p.mean(),
        psi=((share - ref) * np.log(share / ref)).sum(),
    )
    baseline = e02.losses(base, y)
    for name, v in e02.losses(p, y).items():
        row[name] = v.mean()
        row[name + "_delta"], row[name + "_lo"], row[name + "_hi"] = interval(
            v - baseline[name], ids
        )
    return row


def explain(model, name, x, y, years, cfg):
    rows = []
    importance = []
    for label, mask in [("2022-23", years < 2024), ("2024-Mar2025", years >= 2024)]:
        sample = x[mask]
        perm = permutation_importance(
            model,
            sample,
            y[mask],
            scoring="neg_log_loss",
            n_repeats=cfg["repeats"],
            random_state=cfg["seed"],
            n_jobs=1,
        )
        importance.append(perm.importances_mean)
        for j, feature in enumerate(cfg["features"]):
            pdp = partial_dependence(
                model,
                sample,
                [j],
                method="brute",
                response_method="predict_proba",
                grid_resolution=5,
                percentiles=(0.05, 0.95),
            )
            grid = pdp["grid_values"][0]
            vals = pdp["average"][0]
            rows.append(
                dict(
                    model=name,
                    window=label,
                    n=len(sample),
                    feature=feature,
                    importance=perm.importances_mean[j],
                    permutation_sd=perm.importances_std[j],
                    grid_low=grid[0],
                    grid_high=grid[-1],
                    pd_low=vals[0],
                    pd_high=vals[-1],
                )
            )
    rho = spearmanr(*importance).statistic
    return pd.DataFrame(rows).assign(rank_spearman=rho)


def benchmark(cfg, train, test):
    cols = cfg["features"]
    x = train[cols].to_numpy(dtype=float)
    y = train.target.to_numpy(int)
    z = test[cols].to_numpy(dtype=float)
    outcome = test.target.to_numpy(int)
    years = test.as_of_date.dt.year.to_numpy()
    ids = test.loan_id.to_numpy()
    rows, annual, explanations = [], [], []
    base = None
    edges = cfg["psi_edges"]
    for name, model in models(cfg).items():
        start = time.perf_counter()
        model.fit(x, y)
        mid = time.perf_counter()
        p = np.clip(model.predict_proba(z)[:, 1], 1e-10, 1 - 1e-10)
        print(f"{name} fit {mid-start:.4f}s predict {time.perf_counter()-mid:.4f}s", flush=True)
        if base is None:
            base = p
        ref = distribution(model.predict_proba(x)[:, 1], edges)
        rows.append(dict(model=name, **metrics(outcome, p, base, ids, ref, edges)))
        for year in np.unique(years):
            m = years == year
            annual.append(
                dict(
                    model=name, year=year, **metrics(outcome[m], p[m], base[m], ids[m], ref, edges)
                )
            )
        explanations.append(explain(model, name, z, outcome, years, cfg))
    return pd.DataFrame(rows), pd.DataFrame(annual), pd.concat(explanations)


def study(cfg):
    frame = load(cfg)
    train, test = split(frame, cfg)
    print(
        len(frame), len(train), train.target.sum(), train.loan_id.nunique(), len(test), flush=True
    )
    with threadpool_limits(limits=1):
        overall, yearly, xai = benchmark(cfg, train, test)
    labels = ["Logistic", "Spline logistic", "Histogram boost"]
    svg = evidence.panels(
        "Behavioural default prediction and explanation stability",
        "Retrospective OOT · 2022–23 versus 2024–March 2025 · bar lengths show magnitudes",
        [
            ("Brier score · lower is better", labels, overall.brier, ".6f"),
            (
                "Permutation ranks · Spearman correlation",
                labels,
                xai.groupby("model", sort=False).rank_spearman.first(),
                ".3f",
            ),
        ],
    )
    extra = dict(
        sklearn=sklearn.__version__,
        sampled=len(frame),
        train=len(train),
        train_loans=train.loan_id.nunique(),
        train_events=int(train.target.sum()),
        oot=len(test),
        train_end=str(train.as_of_date.max().date()),
    )
    files = [
        cfg["source"],
        "research/experiments/e02.py",
        *sorted(Path().glob(cfg["monthly"])),
        *sorted(Path().glob(cfg["static"])),
    ]
    return (
        {
            "model_comparison": overall,
            "temporal_metrics_by_year": yearly,
            "explanation_stability": xai,
        },
        ("e04_performance_and_xai", svg),
        files,
        extra,
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
