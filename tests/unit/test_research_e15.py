import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from research.experiments import e15


def test_constrained_ridge_shrinkage_and_determinism():
    x = np.array([[-1.0, 0.0], [1.0, 0.0], [0.0, -1.0], [0.0, 1.0]])
    y = np.array([0.1, 0.4, 0.4, 0.1])
    signs = np.array([1, -1])

    def solve(penalty):
        return e15.risk_ridge(x, y, x, signs, penalty, 1e-6)

    pred, coef = solve(0.5)
    assert (coef > 0).all() and (solve(2)[1] < coef).all()
    assert pred[0] < pred[1] and pred[2] > pred[3]
    np.testing.assert_array_equal(pred, solve(0.5)[0])
    np.testing.assert_allclose(e15.risk_ridge(x, 1 - y, x, signs, 0.5, 1e-6)[1], 0)
    with pytest.raises(ValueError):
        solve(0)


def test_support_boundary_and_constant_feature():
    x = np.array([[1.0, 2.0], [3.0, 2.0]])
    np.testing.assert_array_equal(e15.support(x, np.array([3.0, 2.0]))[0], [0.0, 0.0])
    np.testing.assert_array_equal(e15.support(x, np.array([0.0, 3.0]))[0], [1.0, np.inf])


def test_lag_is_mature_and_macro_release_is_inclusive():
    dates = pd.date_range("2019-03-01", periods=6, freq="QS-MAR")
    targets = pd.DataFrame({"origin": dates, "observed": np.arange(6) / 100})
    macro = pd.DataFrame(
        {"date": pd.to_datetime(["2018-01-01", "2019-12-02", "2019-12-03"]), "x": [0.0, 1.0, 999.0]}
    )
    panel = e15.with_lag(e15.e06.align(targets, macro, 90))
    assert panel.lag_pd.iloc[:4].isna().all()
    assert panel.iloc[4].lag_origin == dates[0]
    assert panel.iloc[4].released == dates[4]
    assert panel.iloc[4].x == 1
    assert panel.iloc[5].lag_pd == pytest.approx(0.01)
    assert len(e15.e06.history(panel, dates[4])) == 1


def test_no_future_outcome_or_macro_in_forecast():
    cfg = json.loads(Path("research/configs/e15.json").read_text())
    dates = pd.date_range("2010-03-01", periods=20, freq="QS-MAR")
    targets = pd.DataFrame({"origin": dates, "observed": np.linspace(0.01, 0.03, 20)})
    macro = pd.DataFrame({"date": dates - pd.Timedelta(days=90)})
    for name in cfg["features"]:
        macro[name] = np.arange(20, dtype=float)

    def forecast():
        panel = e15.with_lag(e15.e06.align(targets, macro, 90))
        past = e15.e06.history(panel, dates[15])
        x = panel.loc[[15] * 3, list(cfg["features"])]
        return e15.challengers(past, x, cfg)[0]

    before = forecast()
    targets.loc[12:, "observed"] = 0.99
    macro.loc[16:, list(cfg["features"])] = 10000.0
    after = forecast()
    for model, pred in before.items():
        np.testing.assert_array_equal(pred, after[model])


def test_artifacts_and_scenario_consistency():
    root = Path("reports/e15")
    meta = json.loads((root / "input.json").read_text())
    assert meta["code_sha256"] == e15.evidence.digest(e15.__file__)
    for name, digest in meta["output_sha256"].items():
        assert e15.evidence.digest(root / name) == digest
    table = pd.read_csv(root / "scenario_ordering_summary.csv")
    assert table.groupby("model").origin.nunique().tolist() == [25] * 6
    assert table.ordered.all()
    assert ((table.upside <= table.base) & (table.base <= table.downside)).all()
    audit = pd.read_csv(root / "predictor_support_audit.csv")
    assert (audit.release <= audit.origin).all() and (audit.latest_maturity <= audit.origin).all()
    assert (audit.out_of_support == (audit.distance > 0)).all()
    assert audit.loc[audit.origin == "2020-12-01", "driver"].item() == "UNRATE"
    summary = pd.read_csv(root / "macro_index_comparison.csv")
    overall = summary[summary.regime == "overall"].set_index("model")
    np.testing.assert_allclose(overall.rmse_bp.iloc[:3], [134.62, 1989.12, 136.41], atol=0.005)
