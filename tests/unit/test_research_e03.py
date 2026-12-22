import json

import numpy as np
import pandas as pd
import pytest
from research.experiments.e03 import CONFIG, audit, components, estimates, run, selection, study


def sample():
    return pd.DataFrame(
        dict(
            loan_id=["a", "a", "b", "c"],
            default_episode_id=[1, 2, 1, 1],
            default_date=pd.to_datetime(["2022-01-01", "2023-03-01", "2023-04-01", "2024-03-01"]),
            resolution_date=pd.to_datetime(["2022-04-01", "2024-03-01", "2025-04-01", None]),
            terminal_date=pd.to_datetime(["2022-05-01", "2024-03-01", "2025-04-01", None]),
            months_to_resolution=[3.0, 12.0, 24.0, np.nan],
            split="OOT",
            vintage_year=2021,
            resolved_flag=[True, True, True, False],
            cured_flag=[True, False, False, False],
            resolution_type=["CURE", "THIRD_PARTY_SALE", "REO_FORECLOSURE", "UNRESOLVED"],
            cure_lgd_fallback_used=False,
            p=0.75,
            c=0.2,
            s=0.8,
            factor=1.1,
            pred=0.385,
            y=[0.1, 0.6, 0.9, np.nan],
        )
    )


def test_followup_and_censoring():
    cfg = json.loads(CONFIG.read_text())
    f = audit(sample(), pd.Timestamp(cfg["cutoff"]))
    assert f.age.tolist() == [50, 36, 35, 24]
    assert f.later_terminal.tolist() == [True, False, False, False]
    cohorts, _, diag = study(f, cfg)
    assert cohorts.iloc[-1].unresolved_share == 1
    assert cohorts.iloc[-1].resolved_by_24m_share == 0
    assert pd.isna(cohorts.iloc[-1].resolved_by_36m_share)
    assert diag.loc[diag.group == "at_least_36m", "resolved"].iloc[0] == 2
    assert diag.iloc[0].target_min == pytest.approx(0.4)
    assert diag.iloc[0].target_max == pytest.approx(0.65)


def test_future_resolution_rejected():
    f = sample()
    f.loc[0, "resolution_date"] = pd.Timestamp("2026-04-01")
    with pytest.raises(ValueError):
        audit(f, pd.Timestamp("2026-03-01"))


def test_decomposition_and_cluster():
    f = sample().iloc[:3]
    parts = components(f)
    np.testing.assert_allclose(parts.probability, [0.15, -0.45, -0.45])
    np.testing.assert_allclose(parts.non_cure_severity, [0, 0.2, -0.1])
    np.testing.assert_allclose(parts.cure_severity, [0.1, 0, 0])
    np.testing.assert_allclose(parts.calibration, 0.035)
    np.testing.assert_allclose(parts.sum(axis=1), f.pred - f.y)
    result = selection(f, "test", "all", estimates(f))
    assert result["bias_change_hi"] == 0
    assert result["bias_hi"] == pytest.approx(result["bias"] + 1.96 * 2 * (0.9 - 1.6 / 3) / 3)


def test_deterministic_exports(tmp_path):
    cfg = json.loads(CONFIG.read_text())
    cfg["artifact_dir"] = str(tmp_path)
    config = tmp_path / "config.json"
    config.write_text(json.dumps(cfg))
    (tmp_path / "config_snapshot.json").write_text("{}")
    f = sample()
    f.rename(
        columns=dict(
            p="predicted_cure_probability",
            c="predicted_cure_lgd",
            s="predicted_non_cure_lgd",
            factor="expected_lgd_calibration_factor",
            pred="predicted_lgd",
            y="realized_lgd_model_target",
        )
    ).to_parquet(tmp_path / "lgd_episodes.parquet")
    e = f.pred - f.y
    pd.DataFrame(
        [
            dict(
                split="OOT",
                default_episodes=4,
                resolved_defaults=3,
                predicted_lgd=0.385,
                realized_mean_lgd=f.y.mean(),
                mae=e.abs().mean(),
                rmse=np.sqrt((e**2).mean()),
                oe_ratio=f.y.mean() / 0.385,
            )
        ]
    ).to_csv(tmp_path / "backtesting_split.csv", index=False)
    run(config, tmp_path / "a")
    run(config, tmp_path / "b")
    for path in (tmp_path / "a").iterdir():
        assert path.read_bytes() == (tmp_path / "b" / path.name).read_bytes()
