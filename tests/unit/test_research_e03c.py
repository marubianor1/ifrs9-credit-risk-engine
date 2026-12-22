import json

import pandas as pd
import pytest
from research.experiments.e03c import BASE, CONFIG, COST, REC, reconstruct, replay, summarize

CFG = json.loads(CONFIG.read_text())


def test_default_month_excluded_and_end_censored():
    entries = list(replay(range(5), [False, True, True, False, False], CFG["rules"]))
    assert {rule: (entry, cure) for rule, entry, cure in entries} == {
        BASE: (1, 4),
        "strict_3m": (1, None),
        "strict_6m": (1, None),
        "strict_12m": (1, None),
    }
    full = list(replay(range(13), [True] + [False] * 12, CFG["rules"]))
    assert [(entry, cure) for _, entry, cure in full] == [(0, 2), (0, 3), (0, 6), (0, 12)]


def test_reentry_resets_streak_or_opens_new_episode():
    result = list(
        replay(range(7), [True, False, False, True, False, False, False], {BASE: 2, "strict_3m": 3})
    )
    assert result == [(BASE, 0, 2), (BASE, 3, 5), ("strict_3m", 0, 6)]


def test_reporting_gap_starts_clean_group_without_default_offset():
    dates = [1, 2, 4, 5, 6]
    result = list(replay(dates, [True, False, False, False, False], {BASE: 2, "strict_3m": 3}))
    assert result == [(BASE, 0, 6), ("strict_3m", 0, 6)]
    with pytest.raises(ValueError):
        list(replay([1, 1], [True, False], CFG["rules"]))


def test_terminal_reuse_and_determinism():
    series = pd.DataFrame(
        dict(
            loan_id="a",
            t=range(624, 630),
            bad=[True, False, False, True, True, True],
            balance=100.0,
            rate=0.0,
        )
    )
    terminals = pd.DataFrame(
        [
            dict(
                loan_id="a",
                terminal=629,
                code="09",
                actual_loss=40.0,
                zero_balance_removal_upb=100.0,
                **dict.fromkeys(REC + COST, 0.0),
            )
        ]
    )
    terminals["sale"] = -60.0

    def evaluate():
        f = reconstruct(series, terminals, CFG)
        f["pred"] = 0.5
        return summarize(f, CFG)

    first = evaluate()
    for a, b in zip(first, evaluate(), strict=True):
        pd.testing.assert_frame_equal(a, b, check_exact=True)
    s, d = first
    assert s.iloc[0].episodes == 2 and s.iloc[1].episodes == 1
    assert d.iloc[0].repeated_signed_recoveries == -60
    assert d.iloc[0].repeated_positive_loss == 40
    assert d.iloc[1].repeated == 0
    assert s.iloc[1].realized == pytest.approx(0.4)
