import pandas as pd
from research.experiments import e07


def test_stage_priority_and_cure():
    f = pd.DataFrame(
        dict(
            loan_id="a",
            t=[1, 2, 3, 4, 5, 6],
            ratio=[2, 1, 1, 1, 3, 1],
            fixed=False,
            available=True,
            active=[False] * 4 + [True, False],
        )
    )
    assert e07.stages(f, 2, None).tolist() == [2, 2, 2, 1, 3, 1]


def test_absolute_threshold_and_gap():
    f = pd.DataFrame(
        dict(
            loan_id=["a", "a", "b"],
            t=[1, 3, 4],
            delta=[0.005, 0.004, 0.006],
            fixed=False,
            available=[True, True, False],
            active=False,
        )
    )
    assert e07.stages(f, None, 0.005).tolist() == [2, 1, 1]


def test_bias_direction():
    f = pd.DataFrame(
        dict(
            loan_id=["a", "b"],
            months_to_default_band="4-6",
            current_ltv_band="UNKNOWN",
            ead_at_default=10.0,
            **dict.fromkeys(e07.METHODS.values(), 8.0),
        )
    )
    result = e07.exposure(f)
    assert result.bias.eq(-2).all()
    assert result.rmse.eq(2).all()
