"""WP2 · Measured and missing workout outcomes."""

import streamlit as st

from app.research.views import cards, figure, heading, show, table

heading("WP2 · LGD & competing exits", "Retrospective workout evidence · Frozen predictions")
st.subheader("E13 · How does the ranking change?")
exclude = st.toggle("Exclude 5,723 fallback zeros", help="1,780 mature and 3,943 immature cures.")
d = table(
    "e13/cohort_calibration_comparison", "cohort scope model n observed predicted mae rmse oe"
)
scope = "excluding_fallback" if exclude else "recorded"
sample = d[d.scope == scope].sort_values(["cohort", "mae"], ascending=[False, True])
leaders = sample.drop_duplicates("cohort")
if not leaders.empty:
    cards(
        *[
            (f"{r.cohort.title()} · lowest MAE", f"{r.model} · {r.mae:.3f}")
            for r in leaders.itertuples()
        ]
    )
show(sample.drop(columns="scope"))
st.caption(
    "Lowest MAE appears first within each cohort. Excluding fallback cures changes the "
    "sample. It cannot establish true zero loss."
)
if not exclude:
    figure("e13")
st.subheader("E16 · What can the observed amounts establish?")
bounds = table(
    "e16/lgd_partial_identification_bounds",
    "cohort scope supported episodes lower point upper oe_lower oe_upper",
)
mature = bounds[(bounds.cohort == "mature") & (bounds.scope == "resolved")]
if not mature.empty:
    r = mature.iloc[0]
    cards(
        ("Supported outcomes", f"{r.supported:,} / {r.episodes:,}"),
        ("Mean LGD bounds", f"[{r.lower:.2%}, {r.upper:.2%}]"),
        ("O/E bounds", f"[{r.oe_lower:.3f}, {r.oe_upper:.3f}]"),
    )
    st.caption(
        "Manski bounds assign unsupported amounts zero or one. The interval describes "
        "missing evidence. Sampling uncertainty is separate. E16 includes later resolutions."
    )
st.markdown("**Artificial truncation · landmark minus full follow-up**")
trunc = table(
    "e16/artificial_truncation_eval",
    "months policy mature_n supported mean_lgd_shift oe_shift mae_shift mae_lo mae_hi rmse_shift",
)
if not trunc.empty:
    policy = st.selectbox("Outcome convention", trunc.policy.unique().tolist())
    show(trunc[(trunc.policy == policy) & trunc.months.isin([12, 24])].drop(columns="policy"))
    st.caption("Shifts use decimal units. MAE limits are loan-clustered 95% intervals.")
figure("e16")
st.subheader("Earlier evidence")
studies = {
    "E05 · Competing exits": (
        "e05/lifetime_pd_comparison",
        "cohort month model n observed predicted brier",
    ),
    "E03 · Resolution selection": (
        "e03/cohort_maturity_summary",
        "split default_year episodes resolved unresolved predicted realized",
    ),
    "E03B · Post-cure flows": (
        "e03b/target_sensitivity_comparison",
        "scope target n predicted realized mae",
    ),
    "E03C · Probation": (
        "e03c/probation_sensitivity_summary",
        "scope rule episodes resolved unresolved cures",
    ),
    "E03D · Terminal ownership": (
        "e03d/attribution_rules_summary",
        "rule n predicted realized mae oe",
    ),
}
key, fields = studies[st.selectbox("Workout or exit study", list(studies))]
prior = table(key, fields)
if key.startswith("e05"):
    prior = prior[prior.month.isin([12, 24, 36])]
show(prior)
figure(key.split("/")[0])
