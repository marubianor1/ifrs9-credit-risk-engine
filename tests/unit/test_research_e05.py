import numpy as np
import pandas as pd
import pytest
from research.experiments import e05


def test_competing_survival():
    d = np.array([[0.1], [0.1]])
    cif, paid, active = e05.incidence(d, d)
    assert cif[-1, 0] == pytest.approx(0.18)
    np.testing.assert_allclose(cif + paid + active, 1)


def test_censored_weight_and_prepayment():
    w = e05.weights(np.array([1, 1, 2, 3]), np.array([0, 2, 1, 0]), 2)
    np.testing.assert_allclose(w, [0, 1, 1.5, 1.5])


def test_calendar_maturity():
    frame = pd.DataFrame(
        dict(start_date=pd.to_datetime(["2017-12-01", "2018-01-01", "2021-01-01", "2022-12-01"]))
    )
    train, test = e05.samples(
        frame,
        dict(
            months=36,
            fit_cutoff="2020-12-01",
            first_test_year=2021,
            last_test_year=2022,
            cutoff="2025-01-01",
        ),
    )
    assert train.index.tolist() == [0]
    assert test.index.tolist() == [2]
