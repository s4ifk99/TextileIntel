from __future__ import annotations

from datetime import date
from decimal import Decimal

import pandas as pd
import streamlit as st

from sku_intel.db.read_queries import BrowseFilters, distinct_column_values, snapshots_for_browse
from sku_intel.ui._bootstrap import configure_page
from sku_intel.ui._db import session_scope_readonly
from sku_intel.ui._sidebar import postgres_unreachable, render_sidebar, show_postgres_setup_main

configure_page()

st.title("Browse assortment")

company_id, _slug, as_of, _a, _b = render_sidebar(show_date_range=False)

if company_id is None:
    if postgres_unreachable():
        show_postgres_setup_main()
    else:
        st.info(
            "Database is reachable but there are no companies yet. Run: `sku-intel-worker seed-companies`"
        )
    st.stop()

if as_of is None:
    st.stop()


@st.cache_data(ttl=120)
def _distinct(cid: int, day_s: str, column: str) -> list[str]:
    day = date.fromisoformat(day_s)
    with session_scope_readonly() as s:
        return distinct_column_values(s, cid, day, column)


def _safe_decimal(s: str | None) -> Decimal | None:
    if not s or not str(s).strip():
        return None
    try:
        return Decimal(str(s).strip().replace(",", ""))
    except Exception:
        return None


@st.cache_data(ttl=60)
def _browse_rows(cid: int, day_s: str, filters_key: tuple) -> list[dict]:
    day = date.fromisoformat(day_s)
    f = BrowseFilters(
        category=filters_key[0] or None,
        stock_status=filters_key[1] or None,
        colour_family=filters_key[2] or None,
        price_min=_safe_decimal(filters_key[3]),
        price_max=_safe_decimal(filters_key[4]),
        title_contains=filters_key[5] or None,
        material_contains=filters_key[6] or None,
    )
    with session_scope_readonly() as s:
        rows = snapshots_for_browse(s, cid, day, filters=f, limit=8000)
        out: list[dict] = []
        for r in rows:
            mat_label = None
            if r.material_normalized and isinstance(r.material_normalized, dict):
                mat_label = r.material_normalized.get("label")
            out.append(
                {
                    "title": r.title,
                    "current_price": float(r.current_price) if r.current_price is not None else None,
                    "category": r.category,
                    "material": mat_label or r.material_raw,
                    "colour_family": r.colour_family,
                    "stock_status": r.stock_status,
                    "promo_flag": r.promo_flag,
                    "product_url": r.product_url,
                    "sku_key": r.sku_key,
                }
            )
        return out


st.subheader("Filters")
col1, col2 = st.columns(2)
with col1:
    cats = [""] + _distinct(company_id, as_of.isoformat(), "category")
    cat = st.selectbox("Category contains", cats, index=0)
    stocks = [""] + _distinct(company_id, as_of.isoformat(), "stock_status")
    stock = st.selectbox("Stock status", stocks, index=0)
    colours = [""] + _distinct(company_id, as_of.isoformat(), "colour_family")
    colour = st.selectbox("Colour family", colours, index=0)
with col2:
    pmin = st.text_input("Min price (£)", "")
    pmax = st.text_input("Max price (£)", "")
    title_q = st.text_input("Title contains", "")
    mat_q = st.text_input("Material contains", "")

fk = (
    cat or None,
    stock or None,
    colour or None,
    pmin.strip() or None,
    pmax.strip() or None,
    title_q.strip() or None,
    mat_q.strip() or None,
)

data = _browse_rows(company_id, as_of.isoformat(), fk)
df = pd.DataFrame(data)
st.caption(f"{len(df)} row(s) (limit 8000). Links open the live PDP.")

if len(df):
    st.dataframe(
        df,
        column_config={"product_url": st.column_config.LinkColumn("URL")},
        use_container_width=True,
        hide_index=True,
    )
    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode("utf-8"),
        file_name=f"browse_{company_id}_{as_of}.csv",
        mime="text/csv",
    )
else:
    st.info("No rows match filters.")
