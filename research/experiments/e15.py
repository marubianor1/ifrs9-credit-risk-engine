"""Retrospective supervised macro forecasts under the E06 information set."""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import scipy
from scipy.optimize import nnls
from scipy.special import expit, logit
from threadpoolctl import threadpool_limits

if __package__:
    from . import e06, e14, evidence
else:
    import e06
    import e14
    import evidence


def with_lag(panel):
    """Use only outcomes mature at the row's own observation date."""
    prior = panel[["origin", "maturity", "observed"]].rename(
        columns={"origin": "lag_origin", "maturity": "lag_maturity", "observed": "lag_pd"}
    )
    return pd.merge_asof(
        panel.sort_values("origin"),
        prior.sort_values("lag_maturity"),
        left_on="origin",
        right_on="lag_maturity",
        direction="backward",
    )


def risk_ridge(x, y, future, signs, penalty, eps):
    """Solve standardized positive ridge by augmenting the least squares system."""
    if penalty <= 0:
        raise ValueError("Positive penalty required")
    center = x.mean(axis=0)
    sd = x.std(axis=0)
    scale = signs / np.where(sd > 0, sd, 1.0)
    target = logit(np.clip(y, eps, 1 - eps))
    design = np.vstack([(x - center) * scale, np.sqrt(len(y) * penalty) * np.eye(x.shape[1])])
    coef, _ = nnls(design, np.r_[target - target.mean(), np.zeros(x.shape[1])])
    return expit(target.mean() + ((future - center) * scale) @ coef), coef


def support(x, current):
    lower, upper = x.min(axis=0), x.max(axis=0)
    gap = np.abs(current - np.clip(current, lower, upper))
    sd = x.std(axis=0)
    distance = np.divide(gap, sd, out=np.where(gap > 0, np.inf, 0.0), where=sd > 0)
    return distance, lower, upper


def challengers(past, scenarios, cfg):
    fields = cfg["features"]
    names = list(fields)
    signs = np.array([fields[col][1] for col in names])
    x = past[names].to_numpy(float)
    future = scenarios[names].to_numpy(float)
    y = past.observed.to_numpy()
    distance, low, high = support(x, future[0])
    j = distance.argmax()
    flagged = bool(distance[j] > 0)
    weight = 1 / (1 + distance[j])
    index, beta = risk_ridge(
        x, y, np.vstack([future, np.clip(future, low, high)]), signs, cfg["ridge"], cfg["epsilon"]
    )
    fallback = weight * index[3:] + (1 - weight) * y.mean() if flagged else index[:3]
    available = past.lag_pd.notna().to_numpy()
    lag = logit(past.lag_pd.clip(cfg["epsilon"], 1 - cfg["epsilon"]).to_numpy())
    latest = logit(np.clip(y[-1], cfg["epsilon"], 1 - cfg["epsilon"]))
    dynamic, coef = risk_ridge(
        np.column_stack([x, lag])[available],
        y[available],
        np.column_stack([future, np.full(len(future), latest)]),
        np.r_[signs, 1],
        cfg["ridge"],
        cfg["epsilon"],
    )
    audit = dict(
        out_of_support=flagged,
        distance=distance[j],
        driver=fields[names[j]][0] if flagged else "none",
        outside="|".join(fields[k][0] for i, k in enumerate(names) if distance[i] > 0),
        index_weight=weight,
        dynamic_n=available.sum(),
        lag_coefficient=coef[-1],
    )
    for i, col in enumerate(names):
        key = fields[col][0]
        for suffix, value in [
            ("value", future[0, i]),
            ("min", low[i]),
            ("max", high[i]),
            ("distance", distance[i]),
            ("ridge", beta[i]),
            ("dynamic", coef[i]),
        ]:
            audit[key + "_" + suffix] = value
    return dict(
        supervised_macro_index_ridge=index[:3],
        constrained_dynamic_reg=dynamic,
        support_aware_fallback=fallback,
    ), audit


def evaluate(panel, settings, parent, cfg, reference):
    panel = with_lag(panel)
    cols = settings.macro.feature_columns
    rows = []
    audit = []
    for date in pd.date_range(parent["first_origin"], parent["last_origin"], freq="QS-MAR"):
        past = e06.history(panel, date)
        now = panel.loc[panel.origin == date].iloc[0]
        if (
            now.released > date
            or now.maturity > pd.Timestamp(parent["outcomes_through"])
            or now.lag_origin != past.origin.max()
            or (past.lag_maturity > past.origin).any()
            or (past.released > past.origin).any()
        ):
            raise ValueError("Forecast information set violated")
        scenarios = e06.paths(now[cols].astype(float), settings.scenarios.shocks)
        models, info = challengers(past, scenarios, cfg)
        origin = str(date.date())
        audit.append(
            dict(
                origin=origin,
                macro_date=now.date.date(),
                release=now.released.date(),
                n_train=len(past),
                latest_training_origin=now.lag_origin.date(),
                latest_maturity=now.lag_maturity.date(),
                lag_pd=now.lag_pd,
                **info,
            )
        )
        forecasts, rho = e06.forecast(past, now[cols].astype(float), settings)
        y = past.observed.to_numpy()
        strength = e06.fl._economic_strength_features(past[cols])
        stress = e06.fl._economic_strength_features(scenarios)
        z = [
            e14.fit_factor(strength, row, y, rho, settings.vasicek.clipping_epsilon)[0]
            for _, row in stress.iterrows()
        ]
        clipped = e06.fl.vasicek_pit_pd(y.mean(), np.clip(z, -2, 2), rho)
        baseline = dict(
            historical_mean=forecasts.historical_mean.to_numpy(),
            original_vasicek=forecasts.vasicek.to_numpy(),
            clipped_vasicek_z2=clipped,
        )
        target = reference.loc[origin]
        np.testing.assert_allclose(
            [now.observed, now.lag_pd, *[p[0] for p in baseline.values()]],
            target[["observed", "reference", *baseline]].to_numpy(float),
            atol=1e-10,
            rtol=0,
        )
        for model, (base, up, down) in {**baseline, **models}.items():
            rows.append(
                dict(
                    origin=origin,
                    model=model,
                    observed=now.observed,
                    base=base,
                    upside=up,
                    downside=down,
                    upside_bp=(up - base) * 1e4,
                    downside_bp=(down - base) * 1e4,
                    ordered=up <= base <= down,
                    strict=up < base < down,
                    direction_hit=np.sign(base - now.lag_pd) == np.sign(now.observed - now.lag_pd),
                    error_bp=(base - now.observed) * 1e4,
                )
            )
    return pd.DataFrame(rows), pd.DataFrame(audit)


def summarize(rows, split, extreme):
    summary = []
    for model, g in rows.groupby("model", sort=False):
        for regime, f in [
            ("overall", g),
            ("pre_2022", g[g.origin < split]),
            ("2022_onward", g[g.origin >= split]),
        ]:
            squared = f.error_bp**2
            focal = f[f.origin == extreme]
            share = (focal.error_bp**2).sum() / squared.sum() if len(focal) else np.nan
            summary.append(
                dict(
                    model=model,
                    regime=regime,
                    n=len(f),
                    rmse_bp=np.sqrt(squared.mean()),
                    mae_bp=f.error_bp.abs().mean(),
                    directional_accuracy=f.direction_hit.mean(),
                    dec2020_forecast=focal.base.mean(),
                    dec2020_sse_share=share,
                    worst_origin=f.loc[squared.idxmax(), "origin"],
                    worst_sse_share=squared.max() / squared.sum(),
                    ordered=f.ordered.sum(),
                    strict=f.strict.sum(),
                    upside_bp=f.upside_bp.mean(),
                    downside_bp=f.downside_bp.mean(),
                )
            )
    return pd.DataFrame(summary)


def study(cfg):
    meta = json.loads(Path(cfg["parent"]).read_text())
    previous = meta["config"]
    parent = json.loads(Path(previous["parent"]).read_text())["config"]
    path = Path(cfg["parent"]).parent / "vasicek_rho_sensitivity.csv"
    inputs = {
        **meta["input_sha256"],
        "research/experiments/e14.py": meta["code_sha256"],
        str(path): meta["output_sha256"][path.name],
    }
    for name, digest in inputs.items():
        if evidence.digest(name) != digest:
            raise ValueError(f"Parent input changed at {name}")
    original = pd.read_csv(previous["reference"])
    reference = original.pivot(index="origin", columns="model", values="forecast").rename(
        columns={"vasicek": "original_vasicek"}
    )
    reference = reference.join(
        original[original.model == "vasicek"].set_index("origin")[["observed", "reference"]]
    )
    clipped = pd.read_csv(path)
    reference["clipped_vasicek_z2"] = (
        clipped[(clipped.rho_method == "e06_grid") & (clipped["tail"] == "clip_2")]
        .set_index("origin")
        .forecast
    )
    with duckdb.connect(config=evidence.DB) as db:
        db.read_parquet(parent["source"]).create_view("scores")
        targets = db.sql("""
            SELECT cast(as_of_date AS DATE) AS origin, avg(target) AS observed
            FROM scores GROUP BY 1 ORDER BY 1
        """).df()
    panel = e06.align(
        targets, pd.read_csv(parent["macro"], parse_dates=["date"]), parent["publication_days"]
    )
    settings = e06.load_forward_looking_config(Path.cwd(), Path(parent["settings"]))
    with threadpool_limits(limits=1):
        rows, audit = evaluate(panel, settings, parent, cfg, reference)
    if len(audit) != 25 or not np.isfinite(rows.error_bp).all():
        raise ValueError("Incomplete E15 panel")
    summary = summarize(rows, cfg["regime_start"], previous["extreme"])
    labels = ["History", "Vasicek", "Z capped", "Index", "Dynamic", "Fallback"]
    chart = evidence.panels(
        "Forecast error before and after the 2022 split",
        "RMSE in basis points · lower is better · each panel uses its own linear scale",
        [
            (
                "March 2019 – December 2021",
                labels,
                summary.loc[summary.regime == "pre_2022", "rmse_bp"],
                ".2f",
            ),
            (
                "March 2022 – March 2025",
                labels,
                summary.loc[summary.regime == "2022_onward", "rmse_bp"],
                ".2f",
            ),
        ],
    )
    return (
        {
            "macro_index_comparison": summary,
            "predictor_support_audit": audit,
            "scenario_ordering_summary": rows,
        },
        ("e15_macro_index_diagnostic", chart),
        [cfg["parent"], *inputs],
        dict(scipy=scipy.__version__, sklearn=e06.sklearn.__version__),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
