"""Decompose E06 forecast errors under factor refits and tail constraints."""

import json
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.special import ndtri
from sklearn.linear_model import LinearRegression
from threadpoolctl import threadpool_limits

if __package__:
    from . import e06, evidence
else:
    import e06
    import evidence


def correlations(y, settings, cfg):
    grid, _ = e06.fl.calibrate_rho(y, y.mean(), settings)
    eps = settings.vasicek.clipping_epsilon
    v = np.var(ndtri(np.clip(y, eps, 1 - eps)), ddof=1)
    moment = v / (1 + v)
    weight = cfg["regularization_weight"]
    fixed = cfg["fixed_rho"]
    regularized = np.clip((1 - weight) * moment + weight * fixed, *cfg["rho_bounds"])
    return dict(e06_grid=grid, fixed=fixed, moment=moment, regularized=regularized)


def tails(z, training, cfg):
    yield "raw", z
    for cap in cfg["factor_caps"]:
        yield f"clip_{cap}", np.clip(z, -cap, cap)
    yield "winsor", np.clip(z, *np.quantile(training, cfg["winsor_quantiles"]))


def fit_factor(x, current, y, rho, epsilon):
    factors = e06.fl.infer_systematic_factor(y, y.mean(), rho, epsilon)
    model = LinearRegression(positive=True).fit(x, factors)
    effects = (current - x.mean()) * model.coef_
    z = model.predict(current.to_frame().T)[0]
    np.testing.assert_allclose(z, factors.mean() + effects.sum(), atol=1e-10, rtol=0)
    return z, factors, effects


def evaluate(panel, settings, cfg, reference):
    rows = []
    extreme = []
    cols = settings.macro.feature_columns
    for record in reference.itertuples():
        origin = pd.Timestamp(record.origin)
        past = e06.history(panel, origin)
        now = panel.loc[panel.origin == origin].iloc[0]
        x = e06.fl._economic_strength_features(past[cols])
        current = e06.fl._economic_strength_features(now[cols].astype(float).to_frame().T).iloc[0]
        y = past.observed.to_numpy()
        mean = y.mean()
        actual = now.observed
        if (
            past.maturity.max() > origin
            or now.released > origin
            or len(y) != record.training_quarters
        ):
            raise ValueError("Unmatched forecast history")
        for name, rho in correlations(y, settings, cfg).items():
            z, factors, effects = fit_factor(x, current, y, rho, settings.vasicek.clipping_epsilon)
            raw = float(e06.fl.vasicek_pit_pd(mean, z, rho))
            if name == "e06_grid":
                original_z = z
                original = raw
                np.testing.assert_allclose(
                    [actual, rho, raw],
                    [record.observed, record.rho, record.forecast],
                    atol=1e-10,
                    rtol=0,
                )
            frozen = float(e06.fl.vasicek_pit_pd(mean, original_z, rho))
            for rule, used in tails(z, factors, cfg):
                pred = float(e06.fl.vasicek_pit_pd(mean, used, rho))
                row = dict(
                    origin=record.origin,
                    rho_method=name,
                    tail=rule,
                    rho=rho,
                    n_train=len(y),
                    latest_maturity=past.maturity.max().date(),
                    macro_date=now.date.date(),
                    release=now.released.date(),
                    anchor=mean,
                    observed=actual,
                    z_raw=z,
                    z_used=used,
                    z_min=factors.min(),
                    z_max=factors.max(),
                    forecast=pred,
                    changed=used != z,
                    error=pred - actual,
                    absolute_error=abs(pred - actual),
                    squared_error=(pred - actual) ** 2,
                )
                rows.append(row)
                if record.origin == cfg["extreme"]:
                    bridge = dict(
                        e06_error=original - actual,
                        rho_only=frozen - original,
                        factor_refit=raw - frozen,
                        tail_effect=pred - raw,
                    )
                    np.testing.assert_allclose(
                        sum(bridge.values()), pred - actual, atol=1e-12, rtol=0
                    )
                    details = {}
                    for col in cols:
                        details.update(
                            {
                                col: current[col],
                                col + "_min": x[col].min(),
                                col + "_max": x[col].max(),
                                col + "_effect": effects[col],
                            }
                        )
                    extreme.append(
                        dict(
                            **row,
                            **bridge,
                            frozen_z_pd=frozen,
                            raw_pd=raw,
                            z_mean=factors.mean(),
                            **details,
                        )
                    )
    table = pd.DataFrame(rows)
    table["worst_origin"] = ""
    for _, g in table.groupby(["rho_method", "tail"]):
        if len(g) != 25 or g.origin.nunique() != 25:
            raise ValueError("Expected 25 unique origins")
        other = g[g.origin != cfg["extreme"]]
        if len(other) != 24:
            raise ValueError("Missing focal origin")
        for key, val in dict(
            rmse=np.sqrt(g.squared_error.mean()),
            mae=g.absolute_error.mean(),
            rmse_other=np.sqrt(other.squared_error.mean()),
            changed_origins=g.changed.sum(),
            worst_origin=g.loc[g.absolute_error.idxmax(), "origin"],
            bias=g.error.mean(),
        ).items():
            table.loc[g.index, key] = val
    table["sse_share"] = table.squared_error / table.groupby(
        ["rho_method", "tail"]
    ).squared_error.transform("sum")
    return table, pd.DataFrame(extreme)


def study(cfg):
    meta = json.loads(Path(cfg["parent"]).read_text())
    parent = meta["config"]
    inputs = {
        **meta["input_sha256"],
        "research/experiments/e06.py": meta["code_sha256"],
        cfg["reference"]: meta["output_sha256"]["macro_rolling_eval.csv"],
    }
    for name, digest in inputs.items():
        if evidence.digest(name) != digest:
            raise ValueError(f"E06 input changed at {name}")
    with duckdb.connect(config=evidence.DB) as db:
        db.read_parquet(parent["source"]).create_view("scores")
        targets = db.sql("""
          SELECT cast(as_of_date AS DATE) AS origin, avg(target) AS observed
          FROM scores GROUP BY 1 ORDER BY 1
        """).df()
    settings = e06.load_forward_looking_config(Path.cwd(), Path(parent["settings"]))
    macro = pd.read_csv(parent["macro"], parse_dates=["date"])
    panel = e06.align(targets, macro, parent["publication_days"])
    archived = pd.read_csv(cfg["reference"])
    ref = archived[archived.model == "vasicek"]
    with threadpool_limits(limits=1):
        table, extreme = evaluate(panel, settings, cfg, ref)
    focus = table[(table.origin == cfg["extreme"]) & (table.rho_method == "e06_grid")]
    labels = ["Raw", "Clip ±2", "Clip ±3", "Winsor 5–95%"]
    svg = evidence.panels(
        "Factor tail sensitivity at the E06 grid correlation",
        "December 2020 forecast and equal-origin errors across all 25 quarters",
        [
            ("December PD · observed 0.76%", labels, focus.forecast, ".2%"),
            ("Rolling RMSE · basis points", labels, focus.rmse * 10000, ".1f"),
        ],
    )
    return (
        {"vasicek_rho_sensitivity": table, "extreme_origin_decomposition": extreme},
        ("e14_vasicek_diagnostic", svg),
        [cfg["parent"], *inputs],
        dict(sklearn=e06.sklearn.__version__),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
