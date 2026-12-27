import pandas as pd
from research.experiments import e06


def test_publication_lag_and_timestamp_resolution():
    targets = pd.DataFrame({"origin": pd.to_datetime(["2020-03-01"]).as_unit("us")})
    macro = pd.DataFrame({"date": pd.to_datetime(["2019-09-30", "2019-12-31"]), "gdp": [2.0, 99.0]})
    aligned = e06.align(targets, macro, 90)
    assert aligned.gdp.iloc[0] == 2
    assert aligned.maturity.iloc[0] == pd.Timestamp("2021-03-01")


def test_unavailable_outcomes_do_not_enter_training():
    dates = pd.date_range("2019-03-01", periods=5, freq="QS-MAR")
    frame = pd.DataFrame(
        {
            "origin": dates,
            "maturity": dates + pd.DateOffset(months=12),
            "observed": [0.01, 0.02, 0.03, 0.04, 0.05],
        }
    )
    before = e06.history(frame, dates[-1])
    frame.loc[1:, "observed"] = 0.9
    after = e06.history(frame, dates[-1])
    pd.testing.assert_frame_equal(before, after)
    assert len(after) == 1


def test_joint_shock_and_base_integrity():
    x = pd.Series({"mortgage_rate": 4.0, "mortgage_rate_change": 0.25})
    p = e06.paths(
        x, {"BASE": {}, "UPSIDE": {"mortgage_rate": -0.25}, "DOWNSIDE": {"mortgage_rate": 1.0}}
    )
    assert p.loc["DOWNSIDE", "mortgage_rate_change"] == 1.25
    assert p.loc["BASE", "mortgage_rate"] == x.mortgage_rate == 4
