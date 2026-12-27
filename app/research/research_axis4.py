"""Frozen decision simulation summaries only."""

import streamlit as st

from app.research.views import artifact, cards, figure, heading, show, table
from app.services.research import AXIS

heading(
    "Axis 4 · Human–AI simulation",
    "Retrospective E11/E12 predictions · Hypothetical interventions",
    "SIMULATED_BEHAVIOUR",
)
st.warning(
    "All reviewer behaviour is simulated. No analyst decisions were observed. "
    "Human-participant research requires prior ethics approval."
)
manifest = artifact(f"{AXIS}/input")
if manifest and isinstance(manifest.get("config"), dict):
    st.caption(manifest.get("config", {}).get("design", ""))
grid = table(
    f"{AXIS}/sensitivity_grid",
    "scenario policy capacity cost w b s fn decision_cost weighted_error referral_rate "
    "escalation_rate missed_positives false_alarms delta_ai ai_loan_lo ai_loan_hi",
)
labels = {
    "capacity": "Capacity",
    "cost": "Review cost",
    "w": "AI reliance",
    "b": "Reviewer bias",
    "s": "Reviewer noise",
    "fn": "Missed-positive cost",
}


def scenario_name(value):
    if value == "base":
        return "Baseline"
    key, _, amount = value.partition("_")
    return f"{labels.get(key, key)} · {amount}"


if not grid.empty:
    scenario = st.selectbox(
        "Sensitivity scenario", grid.scenario.unique().tolist(), format_func=scenario_name
    )
    selected = grid[grid.scenario == scenario].sort_values("decision_cost")
    r = selected.iloc[0]
    cards(
        ("Capacity", f"{r.capacity:.0%}"),
        ("Review cost", f"{r.cost:.2f}"),
        ("Missed-positive cost", f"{r.fn:g}"),
        ("Reviewer noise", f"{r.s:g}"),
    )
    st.caption(f"AI reliance {r.w:g} · Reviewer bias {r.b:g} · Lower mean decision cost is better.")
    verification = selected[selected.policy == "verification"]
    if not verification.empty:
        change = verification.iloc[0].delta_ai
        st.markdown(f"**Verification versus AI-only** · {change:+.6f} cost units per snapshot")
    show(
        selected[
            [
                "policy",
                "decision_cost",
                "weighted_error",
                "referral_rate",
                "escalation_rate",
                "missed_positives",
                "false_alarms",
            ]
        ]
    )
    st.caption(
        "Rates are fractions of all snapshots. Human-only reviews every case without "
        "escalation. Counts are averages over paired draws."
    )
    with st.expander("Decision cost relative to AI-only · loan-clustered 95% limits"):
        show(selected[["policy", "delta_ai", "ai_loan_lo", "ai_loan_hi"]])
    if scenario == "base":
        figure(AXIS)
