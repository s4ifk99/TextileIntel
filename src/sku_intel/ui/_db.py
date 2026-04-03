"""Lightweight DB access for Streamlit (read-only, no commit)."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy.orm import Session

from sku_intel.db.session import get_session_factory


@contextmanager
def session_scope_readonly() -> Generator[Session, None, None]:
    factory = get_session_factory()
    session = factory()
    try:
        yield session
    finally:
        session.rollback()
        session.close()
