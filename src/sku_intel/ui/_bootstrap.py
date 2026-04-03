"""Call at the top of every Streamlit page."""

from __future__ import annotations

import streamlit as st


def configure_page() -> None:
    st.set_page_config(
        page_title="SKU Intel",
        layout="wide",
        initial_sidebar_state="expanded",
    )
