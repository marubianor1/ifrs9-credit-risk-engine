import numpy as np
import pandas as pd
import pytest
from research.experiments import e04


def test_boundary_and_censoring():
    frame = pd.DataFrame(
        {
            "split": ["TRAIN", "VALIDATION", "OOT", "OOT"],
            "as_of_date": pd.to_datetime(["2021-03-01", "2021-06-01", "2025-03-01", "2025-06-01"]),
        }
    )
    train, test = e04.split(frame, dict(origin="2022-03-01", cutoff="2026-03-01"))
    assert train.index.tolist() == [0]
    assert test.index.tolist() == [2]


def test_paired_interval():
    d, lo, hi = e04.interval(np.array([1.0, 1.0, 0.0]), ["a", "a", "b"])
    assert d == pytest.approx(2 / 3)
    assert hi - lo == pytest.approx(2 * 1.96 * 4 / 9)


def test_psi_distribution_and_seed():
    p = e04.distribution(np.array([0.1, 0.2]), [0, 0.3, 1])
    assert p.sum() == pytest.approx(1)
    assert p.min() > 0
    models = e04.models(dict(seed=42, iterations=5, leaves=3, knots=4))
    assert models["histogram_boosting"][-1].random_state == 42
