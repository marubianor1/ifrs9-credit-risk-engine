"""WP3 · Extrapolation and reporting controls."""

import streamlit as st

from app.research.views import cards, figure, filter_rows, heading, show, table

heading(
    "WP3 · Macro & guardrails",
    "Retrospective forecasts · 90-day release assumption · Revised FRED extract",
)
st.subheader("December 2020 · Extrapolation beyond training support")
factor = table(
    "e14/extreme_origin_decomposition", "origin rho_method tail rho z_raw z_used observed forecast"
)
audit = table(
    "e15/predictor_support_audit", "origin macro_date out_of_support driver distance index_weight"
)
dec = "2020-12-01"
raw = factor[(factor.origin == dec) & (factor.rho_method == "e06_grid") & (factor["tail"] == "raw")]
shock = audit[audit.origin == dec]
if not raw.empty and not shock.empty:
    r, s = raw.iloc[0], shock.iloc[0]
    cards(
        ("Vasicek PD", f"{r.forecast:.4%}"),
        ("Observed", f"{r.observed:.4%}"),
        ("Unemployment excess", f"{s.distance:.2f} SD"),
        ("Index weight", f"{s.index_weight:.2%}"),
    )
with st.expander("E14 · Correlation refits and factor clipping"):
    show(filter_rows(factor, "rho_method", "Asset correlation rule"))
    figure("e14")
st.markdown("**E15 · December scenario forecasts**")
scenarios = table("e15/scenario_ordering_summary", "origin model observed upside base downside")
show(scenarios[scenarios.origin == dec])
st.caption(
    "The support fallback limited the extreme forecast but produced identical December scenarios."
)
if st.toggle("Only origins outside training support", value=True) and not audit.empty:
    audit = audit[audit.out_of_support.eq(True)]
show(filter_rows(audit, "driver", "Driving FRED series"))
figure("e15")
st.subheader("E09 · Numerical narrative checks")
cases = table(
    "e09/narrative_guardrail_audit",
    "case valid existing_flagged existing_returned research_released",
)
bad = cases[cases.valid.eq(False)]
if not bad.empty:
    cards(
        ("Existing · blocked", f"{bad.existing_returned.eq(False).sum()}/{len(bad)}"),
        ("Offline · blocked", f"{bad.research_released.eq(False).sum()}/{len(bad)}"),
    )
st.caption(
    "Mocked responses. A warning can still allow export. The offline rule covers fixed "
    "templates only and is outside the application release path."
)
show(cases)
with st.expander("E06 · Macro forecasts"):
    show(
        filter_rows(
            table("e06/macro_rolling_eval", "origin model observed forecast absolute_error"),
            "model",
            "Forecast model",
        )
    )
    figure("e06")
with st.expander("E07 · Exposure and staging"):
    exposure = table("e07/ead_segment_horizon_eval", "horizon ltv method n bias mae rmse")
    show(filter_rows(exposure, "horizon", "Months to default"))
    stages = table(
        "e07/sicr_threshold_sensitivity", "rule period stage2_share migration_1_to_2 flip_rate"
    )
    show(stages[stages.period == "pooled"])
    figure("e07")
