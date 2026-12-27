import numpy as np
from research.experiments import e09


def test_deterministic_referral_budget():
    scores = np.array([0.2, 0.5, 0.5, 0.1])
    tie = np.array([0.1, 0.3, 0.2, 0.4])
    assert e09.referral(scores, tie, 0.25).tolist() == [False, False, True, False]


def test_research_release_is_fail_closed():
    cases = e09.narrative().set_index("case")
    assert cases.research_released.equals(cases.valid)
    assert cases.loc["fabricated", "existing_flagged"]
    assert cases.loc["rounding", "existing_flagged"]
    assert not cases.loc["sign_percent", "research_released"]


def test_perturbations_repeat_without_mutating_input():
    cfg = dict(
        seed=42,
        missing=[0.2],
        noise=[0.1],
        continuous=["original_ltv"],
        shift_ltv=90,
        shift_weight=4,
    )
    x = np.arange(80.0, 100.0)[:, None]
    original = x.copy()
    a = list(e09.scenarios(x, x, ["original_ltv"], cfg))
    b = list(e09.scenarios(x, x, ["original_ltv"], cfg))
    for (_, left, _), (_, right, _) in zip(a, b, strict=True):
        np.testing.assert_equal(left, right)
    np.testing.assert_equal(x, original)
    np.testing.assert_equal(a[-1][1], x[a[-1][2]])
