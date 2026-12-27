import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from research.experiments import e14

ROOT = Path("reports/e14")


def test_tail_rules_use_training_distribution():
    cfg = {"factor_caps": [2, 3], "winsor_quantiles": [0.05, 0.95]}
    training = np.arange(-5.0, 6.0)
    out = dict(e14.tails(-25.0, training, cfg))
    assert out == {"raw": -25.0, "clip_2": -2.0, "clip_3": -3.0, "winsor": -4.5}
    assert dict(e14.tails(25.0, training, cfg))["winsor"] == 4.5


def test_refit_invariance_under_positive_affine_rescaling():
    x = pd.DataFrame({"strength": [-2.0, -1.0, 0.0, 1.0, 2.0]})
    y = np.array([0.08, 0.04, 0.03, 0.02, 0.01])
    fitted = []
    for rho in [0.04, 0.15]:
        z, _, effects = e14.fit_factor(x, x.iloc[0], y, rho, 1e-6)
        assert effects["strength"] < 0
        fitted.append(float(e14.e06.fl.vasicek_pit_pd(y.mean(), z, rho)))
    assert fitted[0] == pytest.approx(fitted[1], abs=1e-12)


def test_all_rolling_origins_and_error_bridge():
    table = pd.read_csv(ROOT / "vasicek_rho_sensitivity.csv")
    assert len(table) == 400
    assert (table.latest_maturity <= table.origin).all()
    assert (table.release <= table.origin).all()
    raw = table[table["tail"] == "raw"]
    assert raw.groupby("origin").forecast.std().max() < 1e-10
    ref = pd.read_csv("reports/e06/macro_rolling_eval.csv")
    np.testing.assert_allclose(
        raw[raw.rho_method == "e06_grid"].forecast,
        ref[ref.model == "vasicek"].forecast,
        atol=1e-10,
        rtol=0,
    )
    focus = pd.read_csv(ROOT / "extreme_origin_decomposition.csv")
    assert len(focus) == 16
    bridge = focus[["e06_error", "rho_only", "factor_refit", "tail_effect"]].sum(axis=1)
    np.testing.assert_allclose(bridge, focus.error, atol=4e-12, rtol=0)


def test_e14_artifacts():
    manifest = json.loads((ROOT / "input.json").read_text())
    assert manifest["code_sha256"] == e14.evidence.digest(e14.__file__)
    for name, digest in manifest["output_sha256"].items():
        assert e14.evidence.digest(ROOT / name) == digest
