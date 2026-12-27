"""Synthetic fixtures for the simulated Axis 4 reviewer protocol."""

import numpy as np
import pandas as pd
from research.axis_04_human_ai import run_simulation as sim

A = np.array([0.01, 0.045, 0.05, 0.2, 0.001, 0.08])
B = np.array([0.4, 0.1, 0.05, 0.2, 0.001, 0.01])
BASE = dict(fn=20, capacity=0.5, b=0, s=0.5, w=0, cost=0.02)
CFG = dict(seed=20261222, replications=5, blocks=[2, 3, 4], bootstrap_draws=100)


def fixture_panel():
    dates = pd.date_range("2022-03-01", periods=4, freq="QS-MAR")
    panel = pd.DataFrame({"as_of_date": dates.repeat(len(A))})
    for name, x in zip(sim.COLUMNS, (A, B, A), strict=True):
        panel[name] = np.tile(x, 4)
    return (
        panel,
        np.tile(np.array([True, False, True, False, False, False]), 4),
        np.tile(np.arange(6), 4),
    )


def test_policy_masks_and_threshold():
    tie, random, z = sim.streams(7, 1, 0, 6)
    order = sim.queues(A, B, A, 20, tie)
    act, rev, _ = sim.decisions(A, B, order, random, z, capacity=0.5, w=0, bias=0, sd=0, fn=20)
    assert rev.sum(axis=1).tolist() == [6, 0, 3, 3, 3]
    assert set(np.flatnonzero(rev[2])) == set(random[:3])
    assert set(np.flatnonzero(rev[3])) == {1, 2, 5}
    assert set(np.flatnonzero(rev[4])) == {0, 1, 5}
    assert act[4, 0] and not act[4, 5]
    assert np.array_equal(act[1], A >= 1 / 21)
    assert np.array_equal(act[0], B >= 1 / 21)
    for i in (2, 3, 4):
        assert np.array_equal(act[i, ~rev[i]], act[1, ~rev[i]])


def test_no_disagreement_or_capacity():
    tie, random, z = sim.streams(12, 0, 0, 6)
    for cap in (0, 0.5):
        act, rev, _ = sim.decisions(
            A, A, sim.queues(A, A, A, 20, tie), random, z, capacity=cap, w=0, bias=0, sd=0, fn=20
        )
        assert not rev[4].any()
        assert (act == act[1]).all()
        assert rev[2:].sum(axis=1).max() <= int(cap * 6)


def test_label_permutation_and_cost_do_not_change_decisions(monkeypatch):
    scores, y, _ = fixture_panel()
    original = sim.decisions
    calls = []

    def record(*args, **kwargs):
        result = original(*args, **kwargs)
        calls.append(tuple(x.copy() for x in result))
        return result

    monkeypatch.setattr(sim, "decisions", record)
    first = sim.evaluate(scores, y, BASE, CFG)[0]
    baseline = calls.copy()
    calls.clear()
    second = sim.evaluate(scores, ~y, {**BASE, "cost": 0.1}, CFG)[0]
    assert not np.array_equal(first, second)
    for expected, actual in zip(baseline, calls, strict=True):
        for a, b in zip(expected, actual, strict=True):
            np.testing.assert_array_equal(a, b)


def test_paired_determinism_and_costs():
    panel = fixture_panel()
    cfg = {**CFG, "base": BASE, "alternatives": {"cost": [0]}}
    result, grid = sim.simulate(*panel, cfg)
    repeat, again = sim.simulate(*panel, cfg)
    pd.testing.assert_frame_equal(result, repeat)
    pd.testing.assert_frame_equal(grid, again)
    np.testing.assert_allclose(grid.decision_cost, grid.weighted_error + grid.review_cost)
    np.testing.assert_allclose(
        grid.weighted_error, (grid.false_alarms + 20 * grid.missed_positives) / grid.n
    )
    np.testing.assert_allclose(
        grid.decision_cost[:5].values - grid.decision_cost[5:].values,
        grid.review_cost[:5],
        atol=1e-12,
    )
    assert pd.isna(grid.iloc[0].retained_brier)
    assert pd.isna(grid.iloc[1].break_even_cost)
    assert grid.iloc[1].ai_mc_se == 0
