"""Shared presentation primitives for the research portfolio."""

import pandas as pd
import streamlit as st

from app.components.metrics import kpi_row
from app.services.research import FILES, load

REPO = "https://github.com/marubianor1/ifrs9-credit-risk-engine"


def heading(title, subtitle, status="DIAGNOSTIC_ONLY"):
    color = {"CHALLENGER_PROMISING": "green", "SIMULATED_BEHAVIOUR": "orange"}.get(status, "blue")
    st.markdown(f":{color}-background[**{status}**]   :red-background[**E08: BLOCKED**]")
    st.title(title)
    st.caption(subtitle)


def cards(*items):
    kpi_row([(label, value, None) for label, value in items])


def artifact(key):
    value = load(key)
    if value is None:
        st.info(f"Unavailable in this deployment · {FILES[key]}")
    return value


def table(key, fields):
    data = artifact(key)
    names = fields.split()
    if data is None:
        return pd.DataFrame(columns=names)
    if data.empty or not set(names).issubset(data):
        st.info(f"No compatible rows in {FILES[key]}.")
        return pd.DataFrame(columns=names)
    return data[names]


def show(data):
    if data.empty:
        st.caption("No rows to display for this selection.")
        return
    labels = {
        "oe": "O/E",
        "auroc": "AUROC",
        "mae": "MAE",
        "rmse": "RMSE",
        "n": "N",
        "experiment_id": "Study",
        "governance_status": "Status",
        "delta_ai": "Change vs AI-only",
        "ai_loan_lo": "Lower 95%",
        "ai_loan_hi": "Upper 95%",
        "distance": "Excess (SD)",
    }
    display = data.rename(columns=lambda c: labels.get(c, c.replace("_", " ").capitalize()))
    formats = {
        name: st.column_config.NumberColumn(format="%.6f")
        for name in display.select_dtypes(include="float")
    }
    st.dataframe(display, hide_index=True, column_config=formats)


def figure(study):
    svg = artifact(study)
    if svg:
        st.image(svg, caption=f"Published figure · {FILES[study]} · all original comparisons")


def filter_rows(data, column, label):
    if data.empty:
        return data
    selected = st.multiselect(
        label, data[column].dropna().unique().tolist(), placeholder="All options"
    )
    return data[data[column].isin(selected)] if selected else data
