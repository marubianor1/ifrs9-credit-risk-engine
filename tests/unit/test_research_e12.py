import json
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import pandas as pd
import pytest
from research.experiments import e12


def test_blocks_are_contiguous_reproducible_and_paired():
    idx = e12.block_indices(13, 4, 2000, 22)
    np.testing.assert_array_equal(idx, e12.block_indices(13, 4, 2000, 22))
    assert idx.shape == (2000, 13) and idx.min() == 0 and idx.max() == 12
    np.testing.assert_array_equal(np.diff(idx[:, :12].reshape(-1, 4), axis=1), 1)
    means = np.arange(13, dtype=float)
    counts = np.arange(1, 14)
    draws = e12.bootstrap(means, counts, idx)
    assert draws[0] == pytest.approx(np.average(means[idx[0]], weights=counts[idx[0]]))
    np.testing.assert_array_equal(draws, e12.bootstrap(means, counts, idx))
    with pytest.raises(ValueError):
        e12.block_indices(13, 14, 2000, 1)


def test_hac_matches_lag_sum_and_scaling():
    x = np.array([1.0, 2.0, 3.0, 4.0, 6.0, 7.0])
    n = len(x)
    w = np.ones(n)
    assert e12.hac(x, w, 0) == pytest.approx(x.var(ddof=1) / n)
    assert e12.hac(w, w, 3) == 0
    w = np.arange(1, n + 1)
    u = w * (x - np.average(x, weights=w)) / w.sum()
    expected = u @ u + 2 * sum((1 - k / 4) * (u[k:] @ u[:-k]) for k in range(1, 4))
    v = e12.hac(x, w, 3)
    assert v == pytest.approx(expected * n / (n - 1))
    assert v >= 0
    assert e12.hac(2 * x + 3, w * 10, 3) == pytest.approx(4 * v)
    with pytest.raises(ValueError):
        e12.hac(x, w, n)


@pytest.mark.parametrize(
    ("delta", "se", "equivalent"),
    [(0, 0.1, True), (0, 1, False), (1, 0.1, False), (-1, 0.1, False)],
)
def test_tost_requires_both_bounds(delta, se, equivalent):
    result = e12.tost(delta, se, 1, 12)
    assert bool(result["equivalent"]) is equivalent
    assert bool(-1 < result["ci90_lo"] < result["ci90_hi"] < 1) is equivalent
    assert result["lower_p"] == pytest.approx(e12.tost(-delta, se, 1, 12)["upper_p"])
    with pytest.raises(ValueError):
        e12.tost(delta, 0, 1, 12)


def test_cross_section_correlation_matches_explicit_pairs():
    panel = np.array([[1.0, 2.0, 3.0, 4.0], [4.0, 2.0, 5.0, 6.0], [np.nan, 1.0, 4.0, 7.0]])
    means = np.nanmean(panel, axis=0)
    counts = np.isfinite(panel).sum(axis=0)
    out = e12.dependence(panel, means, counts, {"hac_lags": 2, "diagnostic_lags": [1]})
    pairs = [
        (a, b)
        for col in panel.T
        for i, a in enumerate(col)
        for j, b in enumerate(col)
        if i != j and np.isfinite(a + b)
    ]
    centered = np.array(pairs) - np.nanmean(panel)
    expected = np.prod(centered, axis=1).sum() / np.square(centered[:, 0]).sum()
    assert out["same_origin_distinct_loan_corr"] == pytest.approx(expected)
    assert out["shared_pairs_1"] == 8


def test_archived_e12():
    root = Path("reports/e12")
    manifest = json.loads((root / "input.json").read_text())
    assert manifest["code_sha256"] == e12.evidence.digest(e12.__file__)
    for name, digest in manifest["output_sha256"].items():
        assert e12.evidence.digest(root / name) == digest
    blocks = pd.read_csv(root / "block_bootstrap_cis.csv")
    assert len(blocks) == 24
    assert set(blocks.block_quarters) == {2, 3, 4}
    assert (blocks.block_lo < blocks.block_hi).all()
    tests = pd.read_csv(root / "tost_equivalence.csv")
    assert set(tests.metric) == {"brier", "log_loss"}
    assert ((tests.tost_p < tests.alpha) == tests.equivalent).all()
    ElementTree.parse(root / "e12_inference_comparison.svg")
