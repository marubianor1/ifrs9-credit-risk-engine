import json

import numpy as np
import pandas as pd
import pytest
from research.experiments.e02 import CONFIG, Quarter, fit, membership, paired_ci, study, window


def test_purge_boundaries():
    dates = pd.date_range("2019-03-01", "2023-03-01", freq="QS-MAR")
    first = pd.Timestamp("2022-03-01")
    for kind, months in json.loads(CONFIG.read_text())["strategies"].values():
        for origin in dates[12:]:
            idx, age = window(dates, origin, kind, months, first)
            maturity = dates[idx] + pd.DateOffset(months=12)
            assert (maturity <= origin).all()
            if kind == "raw":
                assert not len(idx)
                continue
            assert maturity[-1] == (first if kind == "static" else origin)
            assert age[-1] == 0
            if months:
                assert len(idx) == months // 3
                assert (maturity > origin - pd.DateOffset(months=months)).all()


def test_overlap_and_cluster():
    q1 = Quarter(pd.Timestamp("2022-03-01"), np.array([1, 2]), np.array([0, 1]), np.array([1, 1]))
    q2 = Quarter(pd.Timestamp("2022-06-01"), np.array([1]), np.array([0]), np.array([1, 0]))
    n, shared = membership([q1, q2], np.array([1, 3]), 4)
    assert n == 2
    assert shared.tolist() == [True, False]
    d, lo, hi = paired_ci(np.array([1, 0, 1, 0]), [q1, q2], 4)
    assert d == pytest.approx(2 / 3)
    assert (hi - lo) / 3.92 == pytest.approx(4 / 9)


def test_grouped_fit():
    x = np.repeat([-2.0, -1.0], 2)
    y = np.tile([0, 1], 2)
    a, b = fit(x, y, np.array([9, 1, 3, 1]))
    assert [a, b] == pytest.approx([0, np.log(3)], abs=1e-8)


def test_deterministic_study(tmp_path):
    cfg = json.loads(CONFIG.read_text())
    cfg["source"] = str(tmp_path / "input.parquet")
    data = []
    for k, date in enumerate(pd.date_range("2019-03-01", "2025-03-01", freq="QS-MAR")):
        for i in range(20):
            data.append(
                (
                    date,
                    "OOT" if k >= 12 else "VALIDATION",
                    i + k,
                    0.1 if i < 10 else 0.3,
                    int(i in (0, 10, 11, 12)),
                )
            )
    pd.DataFrame(data, columns=["as_of_date", "split", "loan_id", "pd_raw", "target"]).to_parquet(
        cfg["source"]
    )
    results = study(cfg)
    for left, right in zip(results, study(cfg), strict=True):
        pd.testing.assert_frame_equal(left, right, check_exact=True)
    assert (results[0].snapshots == 260).all()
    assert (results[2].common_disjoint == 4).all()
