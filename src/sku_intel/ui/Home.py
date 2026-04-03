"""Streamlit entry: streamlit run src/sku_intel/ui/Home.py (after pip install -e ".[ui]")."""

from __future__ import annotations

import time
from datetime import date

import streamlit as st
from sqlalchemy.exc import OperationalError

import sku_intel.crawler.sites.dunelm  # noqa: F401 — register Dunelm adapter
from sku_intel.crawler.sites.registry import get_adapter
from sku_intel.db.repositories import list_companies
from sku_intel.db.session import session_scope
from sku_intel.ui._bootstrap import configure_page
from sku_intel.ui._db import session_scope_readonly
from sku_intel.workers.pipeline import IngestProgress, run_ingest

configure_page()


def _fmt_eta(seconds: float) -> str:
    if seconds < 90:
        return f"{int(seconds)} seconds"
    m = int(seconds // 60)
    s = int(seconds % 60)
    return f"{m} min {s} s"


st.title("SKU Intel")
st.markdown(
    """
Internal **retailer assortment** view for purchasing and account conversations.  
Use the sidebar on any page to pick a **retailer** and **crawl date**, then open:

- **Overview** — KPIs, trend line, grounded talking points  
- **Browse assortment** — filterable product table and CSV export  
- **Changes & signals** — diff events and counts in a date range  
- **Intelligence brief** — rendered markdown report for a chosen report day  

**Data source:** same PostgreSQL as `sku-intel-worker` (`SKU_INTEL_DATABASE_URL` / env).  
If Postgres is not running, open **Overview** — setup commands are shown in the **main panel** (the sidebar is too narrow for long commands).

Schedule **`sku-intel-worker daily`** (e.g. cron) so the database gets a fresh crawl each day; then pick the latest **as-of crawl date** in the sidebar.

**Not** intended for public internet — add VPN or auth when deploying.
"""
)

with st.expander("Ingest data (crawl into the database from this browser)", expanded=False):
    st.markdown(
        """
**How long?** Ingest is **discover** (listing pages — often **~1–4 minutes** for Dunelm) then **extract**
(one fetch per product URL — often **~1–4 seconds per product**, very network-dependent).
With the default Dunelm cap (**200** products), a full run is often **~10–25 minutes** end-to-end.
Use a low **product limit** for a quick test (**~1–3 minutes** for ~20 URLs).

From a terminal you get the same progress with  
`sku-intel-worker ingest --company dunelm --date YYYY-MM-DD --progress`.
"""
    )
    try:
        with session_scope_readonly() as s:
            rows = list_companies(s, active_only=True)
            slug_name = [(c.slug, c.name) for c in rows if get_adapter(c.slug)]
    except OperationalError:
        st.warning("Cannot reach PostgreSQL — start the database, then use this panel or the CLI.")
        slug_name = []

    if not slug_name:
        st.info("No active companies with a registered site adapter (nothing to crawl from here).")
    else:
        slug_opts = [s for s, _ in slug_name]
        labels = {s: f"{name} (`{s}`)" for s, name in slug_name}
        company = st.selectbox("Retailer", slug_opts, format_func=lambda x: labels[x])
        crawl_day = st.date_input("Crawl date (stored on snapshots)", value=date.today())
        use_cap = st.checkbox("Limit how many product URLs to fetch (faster test runs)", value=False)
        cap_n = st.number_input("Max products", min_value=1, max_value=50_000, value=30, step=1)
        limit = int(cap_n) if use_cap else None

        if st.button("Start ingest", type="primary"):
            bar = st.progress(0.0, text="Starting…")
            eta_box = st.empty()
            timing: dict[str, float | None] = {"extract_started": None}

            def on_progress(p: IngestProgress) -> None:
                if p.phase == "discover_start":
                    bar.progress(0.03, text="Discovering product URLs (listing pages)…")
                    eta_box.caption(
                        "Typical for Dunelm: ~1–4 min for this step. "
                        "Time left for the whole run appears once product fetches start."
                    )
                elif p.phase == "discover_done":
                    bar.progress(0.1, text=f"Found {p.completed} URLs — fetching each product…")
                    timing["extract_started"] = time.monotonic()
                    eta_box.caption("")
                elif p.phase == "extract" and p.total > 0:
                    frac = p.completed / p.total
                    bar.progress(0.1 + 0.85 * frac, text=f"Products {p.completed} / {p.total}")
                    t0 = timing["extract_started"]
                    if t0 is not None and p.completed >= 2:
                        elapsed = time.monotonic() - t0
                        rate = p.completed / elapsed
                        if rate > 0:
                            rem = (p.total - p.completed) / rate
                            eta_box.caption(f"About **{_fmt_eta(rem)}** left at current pace (estimate).")
                    elif p.completed == 1:
                        eta_box.caption("Estimating time left after the next product…")
                elif p.phase == "upsert":
                    bar.progress(0.96, text="Writing snapshots to the database…")
                    eta_box.caption("")
                elif p.phase == "done":
                    bar.progress(1.0, text="Finished")
                    eta_box.caption("")

            try:
                with session_scope() as session:
                    result = run_ingest(
                        session,
                        company,
                        crawl_day,
                        limit=limit,
                        on_progress=on_progress,
                    )
            except ValueError as e:
                st.error(str(e))
            except Exception as e:
                st.exception(e)
            else:
                st.success(
                    f"Ingest finished: **{result.rows_upserted}** snapshot rows from "
                    f"**{result.urls_discovered}** URLs for `{company}` on **{crawl_day}**. "
                    "Pick this date in the sidebar, or run `sku-intel-worker diff` / `report` for that day."
                )
