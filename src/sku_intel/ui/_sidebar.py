from __future__ import annotations

import os
from datetime import date, timedelta

import streamlit as st
from sqlalchemy.exc import OperationalError

from sku_intel.db.read_queries import list_crawl_dates
from sku_intel.db.repositories import list_companies
from sku_intel.ui._db import session_scope_readonly

_SESSION_DB_DOWN = "si_postgres_unreachable"
_SESSION_PG_ERR = "si_last_pg_error"


def show_postgres_setup_main() -> None:
    """Full setup instructions in the main panel (sidebar is too narrow and truncates commands)."""
    root = os.getcwd()
    err = str(st.session_state.get(_SESSION_PG_ERR, "")).lower()

    st.error("**PostgreSQL is not reachable** (connection refused or wrong host/port).")

    if "connection refused" in err or "could not connect" in err:
        st.warning(
            "**Nothing is listening on 127.0.0.1:5432** — the database is not running. "
            "In a terminal, from your project folder, run (add **sudo** before **docker** if you see permission denied):"
        )
        st.code(f"cd {root}\ndocker compose up -d postgres", language="bash")
        st.markdown(
            "Wait **~15 seconds**, then press **R** here. **First time only**, also run "
            "**`alembic upgrade head`** and **`sku-intel-worker seed-companies`** with your venv active (see Option B)."
        )

    st.markdown("When Postgres is up, **rerun** this page (**R** or browser refresh).")

    st.subheader("Option A — one script (Docker required)")
    st.code(
        f"cd {root}\n"
        "source .venv/bin/activate\n"
        "./scripts/dev_up.sh",
        language="bash",
    )

    st.subheader("Option B — Postgres in Docker, Streamlit on your machine")
    st.code(
        f"cd {root}\n"
        "docker compose up -d postgres\n"
        "# wait until healthy (or ~10s), then:\n"
        "export SKU_INTEL_DATABASE_URL="
        "postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel\n"
        "cp env.example .env   # optional: app loads .env automatically\n"
        "source .venv/bin/activate\n"
        "alembic upgrade head\n"
        "sku-intel-worker seed-companies",
        language="bash",
    )

    st.subheader("Option C — Streamlit + Postgres both in Docker (no localhost DB URL)")
    st.markdown(
        "Uses hostname `postgres` inside the compose network so you avoid “connection refused” "
        "from a bad host/port on the host OS."
    )
    st.code(
        f"cd {root}\n"
        "docker compose --profile ui up --build -d\n"
        "# Open http://127.0.0.1:8501 — run migrations/seed once from the host:\n"
        "export SKU_INTEL_DATABASE_URL=postgresql+psycopg://sku_intel:sku_intel@127.0.0.1:5432/sku_intel\n"
        "source .venv/bin/activate && alembic upgrade head && sku-intel-worker seed-companies",
        language="bash",
    )

    st.markdown(
        "- If `docker` is not installed: install **Docker Engine** + Compose, or run PostgreSQL "
        "some other way and set `SKU_INTEL_DATABASE_URL` to match.\n"
        "- **WSL / VPN / firewall:** if `127.0.0.1:5432` fails, check `docker compose ps` and that "
        "port **5432** is not used by another Postgres.\n"
        f"- If your project is not at `{root}`, replace the `cd` line with your clone path."
    )


def _show_postgres_help_sidebar(exc: BaseException) -> None:
    st.sidebar.error("**Cannot connect to PostgreSQL.**")
    st.sidebar.markdown("→ **See the main panel** for full setup commands (sidebar truncates long lines).")
    st.sidebar.caption(str(exc)[:280] + ("…" if len(str(exc)) > 280 else ""))


@st.cache_data(ttl=120)
def _company_options() -> list[tuple[int, str, str]]:
    with session_scope_readonly() as s:
        rows = list_companies(s, active_only=False)
        # Extract while session is open — ORM rows detach after exit and break cache replay.
        return [(c.id, c.slug, c.name) for c in rows]


@st.cache_data(ttl=120)
def _crawl_dates(company_id: int) -> list[date]:
    with session_scope_readonly() as s:
        return list_crawl_dates(s, company_id)


def render_sidebar(*, show_date_range: bool = False) -> tuple[int | None, str | None, date | None, date | None, date | None]:
    """Returns (company_id, company_slug, as_of_date, range_start, range_end). Any may be None if unset."""
    st.session_state[_SESSION_DB_DOWN] = False

    st.sidebar.header("Account")

    try:
        opts = _company_options()
    except OperationalError as e:
        st.session_state[_SESSION_DB_DOWN] = True
        st.session_state[_SESSION_PG_ERR] = str(e)
        _show_postgres_help_sidebar(e)
        return None, None, None, None, None

    st.session_state.pop(_SESSION_PG_ERR, None)

    if not opts:
        st.sidebar.warning("No companies in database. Run `sku-intel-worker seed-companies`.")
        return None, None, None, None, None

    labels = [f"{name} ({slug})" for _, slug, name in opts]
    ids = [o[0] for o in opts]
    slugs = [o[1] for o in opts]

    default_idx = 0
    if "si_company_id" in st.session_state and st.session_state.si_company_id in ids:
        default_idx = ids.index(st.session_state.si_company_id)

    choice_label = st.sidebar.selectbox("Retailer", labels, index=default_idx)
    idx = labels.index(choice_label)
    company_id = ids[idx]
    company_slug = slugs[idx]
    st.session_state.si_company_id = company_id
    st.session_state.si_company_slug = company_slug

    try:
        dates = _crawl_dates(company_id)
    except OperationalError as e:
        st.session_state[_SESSION_DB_DOWN] = True
        st.session_state[_SESSION_PG_ERR] = str(e)
        _show_postgres_help_sidebar(e)
        return None, None, None, None, None

    if not dates:
        st.sidebar.warning(
            "No snapshots for this retailer yet. Run ingest (CLI or **Home → Ingest data** expander)."
        )
        return company_id, company_slug, None, None, None

    as_of = st.sidebar.selectbox(
        "As-of crawl date",
        dates,
        index=0,
        format_func=lambda d: d.isoformat(),
    )
    st.sidebar.caption(
        f"{len(dates)} crawl day(s) in DB for this retailer — latest **{dates[0].isoformat()}**. "
        "New days appear after `sku-intel-worker daily` (or ingest) runs."
    )

    range_end = dates[0]
    range_start = max(dates[-1], range_end - timedelta(days=90)) if len(dates) > 1 else range_end
    r_start, r_end = range_start, range_end
    if show_date_range:
        st.sidebar.subheader("Trend range")
        col_a, col_b = st.sidebar.columns(2)
        with col_a:
            r_start = st.date_input("From", value=range_start, key="si_range_start")
        with col_b:
            r_end = st.date_input("To", value=range_end, key="si_range_end")
        if r_start > r_end:
            st.sidebar.error("From must be on or before To.")
            return company_id, company_slug, as_of, None, None

    return company_id, company_slug, as_of, r_start, r_end


def postgres_unreachable() -> bool:
    return bool(st.session_state.get(_SESSION_DB_DOWN))
