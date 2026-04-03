from __future__ import annotations

from datetime import date

import streamlit as st

from sku_intel.db.read_queries import get_report, list_report_dates
from sku_intel.ui._bootstrap import configure_page
from sku_intel.ui._db import session_scope_readonly
from sku_intel.ui._sidebar import postgres_unreachable, render_sidebar, show_postgres_setup_main

configure_page()

st.title("Intelligence brief")

company_id, _slug, _as_of, _, _ = render_sidebar(show_date_range=False)

if company_id is None:
    if postgres_unreachable():
        show_postgres_setup_main()
    else:
        st.info(
            "Database is reachable but there are no companies yet. Run: `sku-intel-worker seed-companies`"
        )
    st.stop()


@st.cache_data(ttl=120)
def _report_dates(cid: int) -> list[date]:
    with session_scope_readonly() as s:
        return list_report_dates(s, cid, format="markdown")


dates = _report_dates(company_id)
if not dates:
    st.warning("No markdown reports stored. Run `sku-intel-worker report --company … --date …`.")
    st.stop()

report_day = st.selectbox("Report date", dates, format_func=lambda d: d.isoformat())

tab_md, tab_json = st.tabs(["Markdown", "JSON (structured sample)"])

with tab_md:
    with session_scope_readonly() as s:
        rep = get_report(s, company_id, report_day, "markdown")
        md_body = rep.body if rep else None
    if md_body:
        st.download_button(
            "Download .md",
            md_body.encode("utf-8"),
            file_name=f"brief_{company_id}_{report_day}.md",
            mime="text/markdown",
        )
        st.markdown(md_body)
    else:
        st.info("No markdown body for this date.")

with tab_json:
    with session_scope_readonly() as s:
        jrep = get_report(s, company_id, report_day, "json")
        json_body = jrep.body_json if jrep else None
    if json_body:
        st.json(json_body)
    else:
        st.info("No JSON report for this date — run `report` to generate both formats.")
