"""Load only the named public, aggregate research files. No model dependencies."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[2]
AXIS = "axis_04_human_ai"
PAPERS = {
    1: (
        "Probability calibration and interpretable learning under temporal shift",
        "3fe2298",
        14,
        8,
        6,
    ),
    2: ("Outcome measurement in mortgage workouts and competing exits", "bc5877c", 13, 8, 7),
    3: ("Forecast robustness and human oversight in credit risk decisions", "20ee097", 11, 8, 5),
}
FIGURES = {
    "e01": "rates",
    "e02": "calibration_drift",
    "e03": "lgd_maturity_and_bias",
    "e03b": "cure_lgd_integrity",
    "e03c": "probation_robustness",
    "e03d": "attribution_robustness",
    "e04": "e04_performance_and_xai",
    "e05": "survival_curves",
    "e06": "macro_forecast_comparison",
    "e07": "ead_sicr_robustness",
    "e09": "e09_robustness",
    "e11": "e11_spline_recalibration",
    "e12": "e12_inference_comparison",
    "e13": "e13_survival_lgd",
    "e14": "e14_vasicek_diagnostic",
    "e15": "e15_macro_index_diagnostic",
    "e16": "e16_lgd_identification",
    AXIS: "axis_04_delegation_tradeoffs",
}
TABLES = {
    "e01/results",
    "e02/results_overall",
    "e03/cohort_maturity_summary",
    "e03b/target_sensitivity_comparison",
    "e03c/probation_sensitivity_summary",
    "e03d/attribution_rules_summary",
    "e04/model_comparison",
    "e05/lifetime_pd_comparison",
    "e06/macro_rolling_eval",
    "e07/ead_segment_horizon_eval",
    "e07/sicr_threshold_sensitivity",
    "e09/narrative_guardrail_audit",
    "e10/experiment_synthesis_matrix",
    "e10/validation_gates",
    "e11/results_overall",
    "e12/block_bootstrap_cis",
    "e12/tost_equivalence",
    "e13/cohort_calibration_comparison",
    "e14/extreme_origin_decomposition",
    "e15/predictor_support_audit",
    "e15/scenario_ordering_summary",
    "e16/lgd_partial_identification_bounds",
    "e16/artificial_truncation_eval",
    f"{AXIS}/sensitivity_grid",
}
FILES = {
    **{key: f"reports/{key}.csv" for key in TABLES},
    **{key: f"reports/{key}/{name}.svg" for key, name in FIGURES.items()},
    **{f"{key}/input": f"reports/{key}/input.json" for key in [*FIGURES, "e10"]},
    **{f"wp{i}": f"papers/wp{i}/working_paper_{i}.pdf" for i in PAPERS},
    "literature": "docs/research/literature_matrix.csv",
}


def available(key: str) -> bool:
    return key in FILES and (ROOT / FILES[key]).is_file()


@st.cache_data(show_spinner=False, max_entries=96)
def _read(path: Path, modified_ns: int):
    """Use file modification time as part of the cache key across deployments."""
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    if path.suffix == ".svg":
        svg = path.read_text(encoding="utf-8").strip()
        return svg if svg.startswith("<svg") and svg.endswith("</svg>") else None
    if path.suffix == ".pdf":
        pdf = path.read_bytes()
        return pdf if pdf.startswith(b"%PDF-") else None
    return None


def load(key: str) -> pd.DataFrame | dict | str | bytes | None:
    if key not in FILES:
        return None
    path = ROOT / FILES[key]
    try:
        return _read(path, path.stat().st_mtime_ns)
    except (OSError, ValueError, pd.errors.EmptyDataError):
        return None
