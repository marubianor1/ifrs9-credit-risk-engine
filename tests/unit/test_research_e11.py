import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from research.experiments import e11

OUT = Path("reports/e11")


def test_maturity_boundaries_and_fit_guard():
    origin = pd.Timestamp("2023-03-01")
    frame = pd.DataFrame(
        {
            "as_of_date": pd.to_datetime(["2021-03-01", "2021-06-01", "2022-03-01", "2022-03-02"]),
            "target": [0, 1, 0, 1],
        }
    )
    frame["label_maturity_date"] = frame.as_of_date + pd.DateOffset(months=12)
    assert e11.mature_window(frame, origin, 12).index.tolist() == [1, 2]
    assert e11.mature_window(frame, origin).index.tolist() == [0, 1, 2]
    with pytest.raises(ValueError, match="mature"):
        e11.update(frame, origin, "platt", 12)


def test_paired_loan_intervals_and_changing_membership():
    scores = pd.DataFrame(
        {
            "loan_id": list("aabbcd"),
            "seen": [False, True, False, False, True, True],
            "target": [0, 1, 0, 1, 0, 1],
            e11.LOG: 0.2,
            e11.SPL: 0.3,
            "update": [0.1, 0.7, 0.4, 0.5, 0.2, 0.6],
        }
    )
    scores["ever_seen"] = scores.seen
    result = e11.sensitivity(scores, ["update"])
    pd.testing.assert_frame_equal(result, e11.sensitivity(scores, ["update"]))
    for key, diff in e11.differences(scores, "update"):
        unseen = ~scores.seen.to_numpy()
        delta = diff[unseen].mean() - diff[~unseen].mean()
        influence = np.where(unseen, diff - diff[unseen].mean(), diff[~unseen].mean() - diff) / 3
        by_loan = [influence[scores.loan_id == loan].sum() for loan in "abcd"]
        half = 1.96 * np.sqrt(4 / 3 * np.square(by_loan).sum())
        assert result.loc[2, [key, key + "_lo", key + "_hi"]].tolist() == pytest.approx(
            [delta, delta - half, delta + half]
        )


def test_manifest_and_historical_maturity():
    manifest = json.loads((OUT / "input.json").read_text())
    assert manifest["config_sha256"] == e11.evidence.digest("research/configs/e11.json")
    assert manifest["code_sha256"] == e11.evidence.digest(e11.__file__)
    assert len(manifest["historical_fits"]) == 12
    for fit in manifest["historical_fits"]:
        assert fit["latest_fit_maturity"] <= fit["score_date"]
    assert set(manifest["output_sha256"]) == {
        "results_overall.csv",
        "results_by_origin.csv",
        "loan_disjoint_sensitivity.csv",
        "e11_spline_recalibration.svg",
    }
    for name, digest in manifest["output_sha256"].items():
        assert e11.evidence.digest(OUT / name) == digest


def test_identical_panels_and_purged_folds():
    pooled = pd.read_csv(OUT / "results_overall.csv").set_index("strategy")
    folds = pd.read_csv(OUT / "results_by_origin.csv")
    assert len(pooled) == 6 and len(folds) == 78
    assert folds.groupby(["origin", "strategy"]).size().unstack().eq(1).all().all()
    assert folds.groupby("origin")[["n", "loans", "positives"]].nunique().eq(1).all().all()
    assert pooled.n.eq(101435).all() and pooled.positives.eq(685).all()
    fit = folds[folds.fit_rows > 0]
    assert len(fit) == 52
    assert (fit.latest_maturity <= fit.origin).all()
    assert (
        pd.to_datetime(fit.last_snapshot) + pd.DateOffset(months=12)
        == pd.to_datetime(fit.latest_maturity)
    ).all()
    for base in e11.BASES:
        for metric in e11.LOSSES:
            key = metric + "_vs_" + base
            np.testing.assert_allclose(
                pooled[key], pooled[metric] - pooled.loc[base, metric], atol=2e-12
            )
            assert (pooled[key + "_lo"] <= pooled[key]).all()
            assert (pooled[key + "_hi"] >= pooled[key]).all()
