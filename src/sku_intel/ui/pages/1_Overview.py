from __future__ import annotations

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from sku_intel.db.read_queries import snapshot_daily_counts, snapshot_overview_stats
from sku_intel.ui._bootstrap import configure_page
from sku_intel.ui._db import session_scope_readonly
from sku_intel.ui._sidebar import postgres_unreachable, render_sidebar, show_postgres_setup_main
from sku_intel.ui.talking_points import talking_points_from_overview

configure_page()

st.title("Account overview")

company_id, _slug, as_of, r_start, r_end = render_sidebar(show_date_range=True)

if company_id is None:
    if postgres_unreachable():
        show_postgres_setup_main()
    else:
        st.info(
            "Database is reachable but there are no companies yet. From the project root with venv active, run: "
            "`sku-intel-worker seed-companies`"
        )
    st.stop()

if as_of is None or r_start is None or r_end is None:
    st.stop()


@st.cache_data(ttl=60)
def _daily_counts(cid: int, start_s: str, end_s: str) -> list[tuple[date, int]]:
    start = date.fromisoformat(start_s)
    end = date.fromisoformat(end_s)
    with session_scope_readonly() as s:
        return snapshot_daily_counts(s, cid, start, end)


@st.cache_data(ttl=60)
def _overview(cid: int, day_s: str) -> dict:
    day = date.fromisoformat(day_s)
    with session_scope_readonly() as s:
        return snapshot_overview_stats(s, cid, day)


counts = _daily_counts(company_id, r_start.isoformat(), r_end.isoformat())
stats = _overview(company_id, as_of.isoformat())

c1, c2, c3, c4 = st.columns(4)
c1.metric("Visible rows (as-of day)", f"{stats['snapshot_count']:,}")
med = stats.get("median_price")
c2.metric("Median price (£)", f"{med:.2f}" if med is not None else "—")
c3.metric("Promo-flagged rows", f"{stats['promo_count']:,}")
c4.metric("Promo share", f"{stats['promo_pct']:.1f}%")

st.subheader("Assortment size trend")
if counts:
    df = pd.DataFrame(counts, columns=["crawl_date", "rows"])
    fig = px.line(df, x="crawl_date", y="rows", markers=True, title="Product snapshot rows by crawl day")
    st.plotly_chart(fig, use_container_width=True)
else:
    st.caption("No rows in this date range.")

st.subheader("What you can say (from data only)")
for line in talking_points_from_overview(stats):
    st.markdown(f"- {line}")
