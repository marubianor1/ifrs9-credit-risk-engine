"""Local manuscript downloads and the research bibliography."""

import streamlit as st

from app.research.views import REPO, artifact, filter_rows, heading, show, table
from app.services.research import PAPERS

heading("Papers & literature", "Mario Andres Rubiano Rojas · Independent working paper drafts")
for i, (title, commit, pages, tables, figures) in PAPERS.items():
    with st.container(border=True):
        st.markdown(f"**WP{i} · {title}**")
        st.caption(
            f"{pages} pages · {tables} tables · {figures} figures · "
            f"[{commit}]({REPO}/commit/{commit})"
        )
        pdf = artifact(f"wp{i}")
        if pdf:
            st.download_button(
                f"Download WP{i} PDF", pdf, f"working_paper_{i}.pdf", "application/pdf"
            )
st.subheader("Literature matrix")
refs = table(
    "literature", "reference_id title publication_year research_area evidence_status doi source_url"
)
st.caption("Evidence status distinguishes abstracts, excerpts and selected institutional sources.")
show(filter_rows(refs, "research_area", "Research area"))
