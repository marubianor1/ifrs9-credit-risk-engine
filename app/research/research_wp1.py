"""WP1 · Forecast scoring and temporal inference."""

import streamlit as st

from app.research.views import cards, figure, filter_rows, heading, show, table

heading(
    "WP1 · PD & calibration",
    "Retrospective 12-month default forecasts · March 2022 to March 2025 · "
    "Challenger status applies to the E11 rolling spline.",
    "CHALLENGER_PROMISING",
)
studies = {
    "E11 · Rolling spline": (
        "e11/results_overall",
        "strategy n observed predicted oe auroc brier log_loss",
    ),
    "E12 · Temporal inference": (
        "e12/block_bootstrap_cis",
        "strategy reference metric block_quarters delta loan_lo loan_hi block_lo block_hi",
    ),
    "E04 · Frozen models": (
        "e04/model_comparison",
        "model n observed predicted oe auroc brier log_loss",
    ),
    "E02 · Purged recalibration": (
        "e02/results_overall",
        "strategy snapshots observed mean_pd oe auroc brier log_loss",
    ),
    "E01 · Archived scorecard": (
        "e01/results",
        "period snapshots observed raw_pd calibrated_pd raw_brier calibrated_brier",
    ),
}
key, fields = studies[st.selectbox("Study", list(studies))]
study = key.split("/")[0]
if study in ("e01", "e02"):
    st.caption("Full out-of-time panel · 3,384,069 snapshots · E10 rejected the update.")
else:
    st.caption("Deterministic 3% loan sample · 101,435 snapshots · 13 quarterly origins.")
data = table(key, fields)
if study == "e11":
    comparison = data.set_index("strategy")
    if {"spline_frozen", "spline_rolling_intercept_12m"} <= set(comparison.index):
        base = comparison.loc["spline_frozen"]
        updated = comparison.loc["spline_rolling_intercept_12m"]
        st.markdown("**12-month rolling intercept versus frozen spline**")
        cards(
            ("Brier change", f"{updated.brier/base.brier-1:+.2%}"),
            ("Log loss change", f"{updated.log_loss/base.log_loss-1:+.2%}"),
            ("O/E", f"{base.oe:.3f} → {updated.oe:.3f}"),
        )
column = fields.split()[0]
show(filter_rows(data, column, column.title()))
if study == "e12":
    st.caption(
        "Negative differences favour the strategy. Compare loan-clustered and moving-block "
        "95% intervals. The evaluation windows overlap."
    )
    with st.expander("Intercept versus Platt · equivalence tests"):
        show(
            table(
                "e12/tost_equivalence", "strategy reference metric delta margin tost_p equivalent"
            )
        )
else:
    st.caption("Lower Brier and log loss are better. O/E divides observed by predicted defaults.")
figure(study)
