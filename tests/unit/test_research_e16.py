"""E16 ownership, identification and artificial reporting cutoffs."""

import pandas as pd
import pytest
from research.experiments import e03c, e16


def panel():
    rows = pd.DataFrame(
        dict(
            loan_id=["a", "a", "b"],
            entry=[0, 6, 0],
            cure=[3.0, None, None],
            terminal=[None, 20.0, 12.0],
            last_month=[36, 36, 36],
            code=[None, "03", "09"],
            ead=100.0,
            rate=0.0,
            pred=[0.2, 0.3, 0.4],
            actual_loss=[None, 40.0, 0.0],
            zero_balance_removal_upb=100.0,
            sale=[None, -60.0, -100.0],
            mi_recoveries=[None, 0.0, 0.0],
            non_mi_recoveries=[None, 0.0, 0.0],
            cured=[True, False, False],
            resolved=True,
        )
    )
    rows[e03c.COST] = 0.0
    return e03c.severity(rows)


def test_owner():
    f = panel()
    e16.unique(f)
    f.loc[0, "terminal"] = 20
    with pytest.raises(ValueError, match="Duplicated"):
        e16.unique(f)


def test_missing_and_reported_zero():
    x = panel()
    assert e16.supported(x).tolist() == [False, True, True]
    b = e16.bounds(x)
    assert b["lower"] == pytest.approx(0.4 / 3)
    assert b["upper"] == pytest.approx(1.4 / 3)
    for prefix in ["", "oe_"]:
        assert b[prefix + "lower"] <= b[prefix + "point"] <= b[prefix + "upper"]
    x.loc[2, "mi_recoveries"] = None
    assert e16.bounds(x)["missing"] == 2


def test_inclusive_landmark_and_late_post_cure():
    x = panel()
    early = e16.snapshot(x, 12)
    assert early.resolved.tolist() == [True, False, True]
    assert pd.isna(early.y[1]) and pd.isna(early.sale[1])
    assert e16.snapshot(x, 24).y[1] == pytest.approx(0.4)
    x.loc[2, "cure"] = 4
    x.loc[2, "sale"] = -25
    assert e16.snapshot(x, 11).y[2] == 0
    assert e16.snapshot(x, 12).y[2] == pytest.approx(0.75)


def test_determinism_and_clustered_shifts():
    first = list(e16.contrasts(panel(), 12))
    assert first == list(e16.contrasts(panel(), 12))
    assert first[0]["loans"] == 2
    assert first[0]["mean_lgd_shift"] == pytest.approx(-0.4 / 3)
    assert first[0]["mean_lgd_lo"] < first[0]["mean_lgd_hi"]
    assert list(e16.contrasts(panel(), 24))[0]["mae_shift"] == 0
