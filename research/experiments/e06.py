"""Expanding-window aggregate PD forecasts under an assumed publication lag."""

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import sklearn
from scipy.special import expit, logit
from sklearn.linear_model import LinearRegression, Ridge
from threadpoolctl import threadpool_limits

from ifrs9.macro import forward_looking as fl
from ifrs9.macro.config import load_forward_looking_config

if __package__:
    from . import evidence
else:
    import evidence


def align(targets, macro, days):
    targets = targets.astype({"origin": "datetime64[ns]"})
    m = macro.copy()
    m["released"] = m.date + pd.Timedelta(days=days)
    panel = pd.merge_asof(
        targets.sort_values("origin"),
        m.sort_values("released"),
        left_on="origin",
        right_on="released",
        direction="backward",
    )
    panel["maturity"] = panel.origin + pd.DateOffset(months=12)
    if panel.isna().any().any() or (panel.released > panel.origin).any():
        raise ValueError("Missing or unavailable predictors")
    return panel


def history(panel, origin):
    past = panel[(panel.maturity <= origin) & (panel.origin < origin)]
    if past.empty:
        raise ValueError("No mature history")
    return past


def paths(features, shocks):
    rows = []
    for name in ("BASE", "UPSIDE", "DOWNSIDE"):
        x = features.copy()
        for key, shift in shocks[name].items():
            x[key] += shift
            if key + "_change" in x.index:
                x[key + "_change"] += shift
        rows.append(x)
    return pd.DataFrame(rows, index=["BASE", "UPSIDE", "DOWNSIDE"], dtype=float)


def forecast(past, features, settings):
    cols = settings.macro.feature_columns
    x = past[cols]
    y = past.observed.to_numpy()
    mean = y.mean()
    rho, _ = fl.calibrate_rho(y, mean, settings)
    factors = fl.infer_systematic_factor(y, mean, rho, settings.vasicek.clipping_epsilon)
    model = LinearRegression(positive=True).fit(fl._economic_strength_features(x), factors)
    satellite = Ridge(alpha=1 / settings.satellite.regularization_strength).fit(
        x, logit(np.clip(y, 1e-6, 1 - 1e-6))
    )
    scenarios = paths(features, settings.scenarios.shocks)
    systematic = model.predict(fl._economic_strength_features(scenarios))
    return pd.DataFrame(
        {
            "historical_mean": mean,
            "vasicek": fl.vasicek_pit_pd(mean, systematic, rho),
            "satellite": expit(satellite.predict(scenarios)),
        },
        index=scenarios.index,
    ), rho


def evaluate(panel, settings, cfg):
    rows = []
    stress = []
    for origin in pd.date_range(cfg["first_origin"], cfg["last_origin"], freq="QS-MAR"):
        current = panel[panel.origin == origin]
        past = history(panel, origin)
        assert len(current) == 1 and past.maturity.max() <= origin
        assert current.maturity.iloc[0] <= pd.Timestamp(cfg["outcomes_through"])
        features = current[settings.macro.feature_columns].iloc[0]
        scenarios, rho = forecast(past, features, settings)
        actual = current.observed.iloc[0]
        reference = past.observed.iloc[-1]
        for name, series in scenarios.items():
            pred = series.BASE
            key = dict(origin=origin.date(), model=name)
            rows.append(
                dict(
                    **key,
                    training_quarters=len(past),
                    latest_training_origin=past.origin.max().date(),
                    latest_label_maturity=past.maturity.max().date(),
                    macro_quarter=current.date.iloc[0].date(),
                    assumed_release=current.released.iloc[0].date(),
                    reference=reference,
                    observed=actual,
                    forecast=pred,
                    rho=rho if name == "vasicek" else np.nan,
                    absolute_error=abs(pred - actual),
                    squared_error=(pred - actual) ** 2,
                    direction_hit=int(np.sign(pred - reference) == np.sign(actual - reference)),
                )
            )
            stress.append(
                dict(
                    **key,
                    base=pred,
                    upside=series.UPSIDE,
                    downside=series.DOWNSIDE,
                    upside_bp=10000 * (series.UPSIDE - pred),
                    downside_bp=10000 * (series.DOWNSIDE - pred),
                    ordered=series.UPSIDE <= pred <= series.DOWNSIDE,
                )
            )
    table = pd.DataFrame(rows)
    group = table.groupby("model")
    table["rmse"] = np.sqrt(group.squared_error.transform("mean"))
    table["mae"] = group.absolute_error.transform("mean")
    table["directional_accuracy"] = group.direction_hit.transform("mean")
    return table, pd.DataFrame(stress)


def study(cfg):
    with duckdb.connect(config=evidence.DB) as db:
        db.read_parquet(cfg["source"]).create_view("scores")
        targets = db.sql("""
            SELECT cast(as_of_date AS DATE) AS origin, avg(target) AS observed
            FROM scores GROUP BY 1 ORDER BY 1
        """).df()
    settings = load_forward_looking_config(Path.cwd(), Path(cfg["settings"]))
    macro = pd.read_csv(cfg["macro"], parse_dates=["date"])
    panel = align(targets, macro, cfg["publication_days"])
    with threadpool_limits(limits=1):
        metrics, shocks = evaluate(panel, settings, cfg)
    stats = metrics.drop_duplicates("model")
    sensitivity = shocks.groupby("model", sort=False).downside_bp.mean()
    labels = ["Historical mean", "Vasicek", "Satellite"]
    svg = evidence.panels(
        "Rolling forecasts of 12-month default rates",
        "Quarterly origins · March 2019 to March 2025 · basis points · bars show magnitudes",
        [
            ("Forecast RMSE", labels, stats.rmse * 10000, ".2f"),
            ("Average downside change", labels, sensitivity, "+.2f"),
        ],
    )
    files = [
        cfg["macro"],
        cfg["source"],
        cfg["settings"],
        "src/ifrs9/macro/config.py",
        "src/ifrs9/macro/forward_looking.py",
    ]
    return (
        {"macro_rolling_eval": metrics, "scenario_sensitivity": shocks},
        ("macro_forecast_comparison", svg),
        files,
        dict(sklearn=sklearn.__version__),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
