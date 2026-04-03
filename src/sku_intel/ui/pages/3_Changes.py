from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from sku_intel.db.read_queries import event_type_counts_in_range, events_in_range
from sku_intel.ui._bootstrap import configure_page
from sku_intel.ui._db import session_scope_readonly
from sku_intel.ui._sidebar import postgres_unreachable, render_sidebar, show_postgres_setup_main

configure_page()

st.title("Changes & signals")

company_id, _slug, _, r_start, r_end = render_sidebar(show_date_range=True)

if company_id is None:
    if postgres_unreachable():
        show_postgres_setup_main()
    else:
        st.info(
            "Database is reachable but there are no companies yet. Run: `sku-intel-worker seed-companies`"
        )
    st.stop()

if r_start is None or r_end is None:
    st.stop()


@st.cache_data(ttl=60)
def _events(cid: int, start_s: str, end_s: str) -> list[dict]:
    start = date.fromisoformat(start_s)
    end = date.fromisoformat(end_s)
    with session_scope_readonly() as s:
        evs = events_in_range(s, cid, start, end, limit=8000)
        return [
            {
                "detected_at": e.detected_at.isoformat() if e.detected_at else "",
                "event_type": e.event_type,
                "identity_key": e.identity_key[:20] + "…" if len(e.identity_key) > 20 else e.identity_key,
                "sku_key": e.sku_key or "",
                "payload": str(e.payload)[:200] if e.payload else "",
            }
            for e in evs
        ]


@st.cache_data(ttl=60)
def _event_counts(cid: int, start_s: str, end_s: str) -> list[tuple[str, int]]:
    start = date.fromisoformat(start_s)
    end = date.fromisoformat(end_s)
    with session_scope_readonly() as s:
        return event_type_counts_in_range(s, cid, start, end)


counts = _event_counts(company_id, r_start.isoformat(), r_end.isoformat())
if counts:
    cdf = pd.DataFrame(counts, columns=["event_type", "count"])
    fig = px.bar(cdf, x="event_type", y="count", title="Events by type (calendar day of detected_at)")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.caption("No events in this range — run `diff` after two snapshot days exist.")

rows = _events(company_id, r_start.isoformat(), r_end.isoformat())
if rows:
    st.subheader("Event log")
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
else:
    st.info("No event rows to show.")
