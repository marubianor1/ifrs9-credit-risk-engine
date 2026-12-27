import numpy as np
import pandas as pd
import pytest
from research.experiments.e03b import link, sensitivity


def episodes():
    return pd.DataFrame(
        {
            "loan_id": ["a", "a", "a", "b"],
            "default_episode_id": [1, 2, 3, 1],
            "default_date": pd.to_datetime(
                ["2021-11-01", "2023-01-01", "2024-05-01", "2022-12-01"]
            ),
            "cure_date": pd.to_datetime(["2022-01-01", "2023-04-01", None, "2023-02-01"]),
            "terminal_date": pd.to_datetime(["2023-04-01", "2023-04-01", "2024-07-01", None]),
            "cured_flag": [True, True, False, True],
            "strict": [0.0, 0.4, 0.6, 0.0],
            "y": [0.8, 0.4, 0.6, 0.0],
            "predicted_lgd": 0.3,
            "current_interest_rate_at_default": 0.0,
            "original_interest_rate": 3.0,
            "lgd_exposure_basis": [100, 50, 100, 100],
            "ead_at_default": 100,
            "split": "OOT",
            "scope": True,
        }
    )


def test_lag_and_overlap():
    f = link(episodes(), 12)
    np.testing.assert_allclose(f.lag, [15, 0, np.nan, np.nan], equal_nan=True)
    assert f.same_terminal.tolist() == [True, False, False, False]
    assert f.reused.tolist() == [True, False, False, False]
    assert f.linked.tolist() == [True, False, False, False]
    assert f.chain.nunique() == 3
    assert not link(episodes(), 11).linked.any()


def test_terminal_before_redefault():
    f = episodes()
    f.loc[0, "terminal_date"] = pd.Timestamp("2022-10-01")
    assert not link(f, 12).overlap.any()


def test_chain_sensitivity_deterministic():
    cfg = {"cutoff": "2026-03-01", "probation_months": 12}
    table = sensitivity(link(episodes(), 12), cfg)
    second = sensitivity(link(episodes().iloc[::-1], 12), cfg)
    pd.testing.assert_frame_equal(table, second, check_exact=True)
    assert table.iloc[-1].realized == pytest.approx((0.4 * 0.5 + 0.6) / 3)
    assert table.iloc[-1].merged == 1
    assert table.iloc[-1].n == 3


def test_unresolved_chain_excluded():
    f = episodes()
    f.loc[1, ["strict", "y"]] = np.nan
    table = sensitivity(link(f, 12), {"cutoff": "2026-03-01", "probation_months": 12})
    assert table.iloc[-1].n == 2
