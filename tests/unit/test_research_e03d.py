import pandas as pd
import pytest
from research.experiments import e03c, e03d


def test_terminal_ownership_and_discount():
    f = pd.DataFrame(
        dict(
            loan_id=["x", "x"],
            entry=[1, 6],
            terminal=9,
            cure=[4, 12],
            cured=[True, False],
            resolved=True,
            rate=12.0,
            ead=100.0,
            zero_balance_removal_upb=100.0,
            actual_loss=20.0,
            **dict.fromkeys(e03c.COST + e03c.REC, 0.0),
        )
    )
    f["sale"] = -80.0
    results = dict(e03d.variants(e03c.severity(f)))
    for key in (e03d.LAST, e03d.FIRST, e03d.CUT):
        assert results[key].terminal.count() == 1
    assert results[e03d.LAST].y.iloc[0] == 0
    assert results[e03d.FIRST].y.iloc[0] == pytest.approx(1 - 0.8 / 1.01**8)


def test_matched_keys():
    f = pd.DataFrame(dict(loan_id=["a", "b", "c"], pred=[0.3, 0.4, 0.5], y=[0.2, 0.1, 0.7]))
    full, paired = e03d.compare({e03d.BASE: f, e03d.FIRST: f.iloc[:2]})
    assert full.n.tolist() == [3, 2]
    assert paired.n.tolist() == [2, 2]
    assert paired.realized_change.eq(0).all()
