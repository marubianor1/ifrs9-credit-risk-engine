from pathlib import Path

import pandas as pd
import pytest
from research.experiments.e01 import evaluate


def sample() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "loan_id": ["a", "a", "b", "c"],
            "as_of_date": pd.to_datetime(["2022-03-01", "2022-06-01", "2022-03-01", "2022-03-01"]),
            "target": [0, 0, 1, 0],
            "pd_raw": [0.0, 0.0, 1.0, 1.0],
            "pd_calibrated_12m": [1, 1, 1, 0],
            "split": ["OOT", "OOT", "OOT", "TRAIN"],
        }
    )


def test_paired_cluster_variance(tmp_path: Path) -> None:
    path = tmp_path / "sample.parquet"
    sample().to_parquet(path)
    row = evaluate(path).iloc[-1]
    assert (row.snapshots, row.loans, row.positives) == (3, 2, 1)
    assert row.difference == pytest.approx(2 / 3)
    assert row.se == pytest.approx(4 / 9)


@pytest.mark.parametrize("column,value", [("pd_raw", 1.1), ("target", None), ("loan_id", "a")])
def test_invalid_sample(tmp_path: Path, column: str, value: object) -> None:
    frame = sample()
    frame.loc[2, column] = value
    path = tmp_path / "sample.parquet"
    frame.to_parquet(path)
    with pytest.raises(ValueError):
        evaluate(path)
