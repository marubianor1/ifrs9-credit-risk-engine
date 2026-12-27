"""Study index with historical governance decisions."""

import pandas as pd
import streamlit as st

from app.research.views import cards, filter_rows, heading, show, table
from app.services.research import PAPERS, available

heading("Research overview", "Retrospective Freddie Mac evidence · Read-only aggregate results")
gates = table("e10/validation_gates", "component gate_id measure status")
refs = table("literature", "reference_id")
pdfs = sum(available(f"wp{i}") for i in PAPERS)
cards(
    ("Experiments", "16"),
    ("Compiled PDFs", str(pdfs)),
    ("Verified references", str(len(refs)) if not refs.empty else "—"),
    (
        "E10 gates passed",
        f"{gates.status.eq('PASS').sum()}/{len(gates)}" if not gates.empty else "—",
    ),
    ("E08 integration", "BLOCKED"),
)
st.caption(
    "E01–E16 includes the blocked E08 slot. E03B–D are linked diagnostics. "
    "A promising challenger still requires independent validation."
)
if pdfs < len(PAPERS):
    st.info("Some papers are unavailable. See Papers & Literature for individual downloads.")
st.subheader("Experiment register")
archive = table(
    "e10/experiment_synthesis_matrix",
    "experiment_id governance_status research_question statistical_conclusion",
)
# Later studies are classified for navigation only. E10 is never re-scored.
additions = [
    ("E08", "BLOCKED", "Integrate validated components into ECL", "Prerequisites remain open."),
    ("E10", "DIAGNOSTIC_ONLY", "Assess component readiness", "See the validation gates below."),
    (
        "E11",
        "CHALLENGER_PROMISING",
        "Recalibrate nonlinear PD",
        "Rolling intercept improved both losses.",
    ),
    ("E12", "DIAGNOSTIC_ONLY", "Test temporal dependence", "Overlapping quarters limit precision."),
    (
        "E13",
        "DIAGNOSTIC_ONLY",
        "Compare survival LGD",
        "Excluding fallback zeros reverses rankings.",
    ),
    (
        "E14",
        "DIAGNOSTIC_ONLY",
        "Explain the Vasicek outlier",
        "Raw forecasts survive correlation refits.",
    ),
    ("E15", "DIAGNOSTIC_ONLY", "Limit extrapolation", "Fallback can erase scenario sensitivity."),
    ("E16", "DIAGNOSTIC_ONLY", "Identify recovery amounts", "Missing outcomes leave wide bounds."),
]
index = pd.concat([archive, pd.DataFrame(additions, columns=archive.columns)]).sort_values(
    "experiment_id"
)
show(filter_rows(index, "governance_status", "Filter by status"))
st.caption(
    "E01–E09 decisions come from E10, with E08 reserved. E10–E16 labels summarise "
    "the reports for navigation and do not change the recorded gates."
)
with st.expander("E10 · Validation gates by component"):
    show(filter_rows(gates, "component", "Component"))
st.markdown(
    ":orange-background[**SIMULATED_BEHAVIOUR**]  Axis 4 compares hypothetical reviewers "
    "using mature outcomes. No participant data were collected."
)
