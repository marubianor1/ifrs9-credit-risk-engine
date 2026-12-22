import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from research.experiments import e13


def test_censoring_and_tied_events():
    f = pd.DataFrame(
        dict(
            stop=[1, 1, 2],
            event=[True, False, True],
            y=[0.3, np.nan, 0.9],
            cured=[True, False, False],
        )
    )
    km = e13.curve(f, 2)
    np.testing.assert_allclose(km[:, 0], [1, 2 / 3, 0], atol=1e-12)
    assert km[:, 2].sum() == pytest.approx(0.7)
    assert km[:, 3].sum() == pytest.approx(1 / 3)
    np.testing.assert_array_equal(km, e13.curve(f, 2))


def test_fallback_excluded_only_from_severity():
    f = pd.DataFrame(
        dict(
            cured=[True, True, False, False],
            liquidated=[False, False, True, False],
            fallback=[True, False, False, False],
            y=[0.0, 0.2, 0.8, 0.4],
        )
    )
    result = e13.parts(f)
    assert result["p_cure_given_cure_or_liq"] == pytest.approx(2 / 3)
    assert result["cure_severity"] == pytest.approx(0.2)
    assert result["two_part"] == pytest.approx(0.4)


def test_horizon_and_administrative_age():
    f = pd.DataFrame(
        dict(
            entry=[0, 1],
            last_month=[36, 36],
            cured=[True, False],
            resolved=[True, False],
            cure=[36, np.nan],
            terminal=[np.nan, np.nan],
            ead=[100, 100],
            actual_loss=[np.nan, np.nan],
        )
    )
    f[e13.e03c.COST + e13.e03c.REC] = 0.0
    out = e13.prepare(f, 36, 36, 200000)
    assert out.cohort.tolist() == ["mature", "immature"]
    assert out.event.tolist() == [True, False]
    assert out.fallback.tolist() == [True, False]


def test_e13_artifacts():
    root = Path("reports/e13")
    meta = json.loads((root / "input.json").read_text())
    for name, digest in meta["output_sha256"].items():
        assert e13.evidence.digest(root / name) == digest
    rows = pd.read_csv(root / "cohort_calibration_comparison.csv")
    assert len(rows) == 12
    assert rows.groupby(["cohort", "scope"]).n.nunique().eq(1).all()
    for metric in ["oe", "mae", "rmse"]:
        assert rows[metric].between(rows[metric + "_lo"], rows[metric + "_hi"]).all()
