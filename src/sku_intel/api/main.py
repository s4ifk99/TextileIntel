from __future__ import annotations

from typing import Annotated, Generator

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from sku_intel.db.repositories import get_company_by_slug, get_latest_report, list_companies
from sku_intel.db.session import get_session_factory

app = FastAPI(title="SKU Intel API", version="0.1.0")


def get_db() -> Generator[Session, None, None]:
    factory = get_session_factory()
    db = factory()
    try:
        yield db
    finally:
        db.close()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/companies")
def companies(
    db: Annotated[Session, Depends(get_db)],
    active_only: bool = True,
) -> list[dict[str, str | bool]]:
    rows = list_companies(db, active_only=active_only)
    return [
        {"slug": c.slug, "name": c.name, "base_url": c.base_url, "is_active": c.is_active}
        for c in rows
    ]


@app.get("/companies/{slug}/reports/latest")
def latest_company_report(
    slug: str,
    db: Annotated[Session, Depends(get_db)],
    format: str = "markdown",
) -> dict[str, str | None]:
    co = get_company_by_slug(db, slug)
    if not co:
        raise HTTPException(status_code=404, detail="Company not found")
    r = get_latest_report(db, co.id, format=format)
    if not r:
        raise HTTPException(status_code=404, detail="No report yet")
    return {
        "company_slug": slug,
        "report_date": r.report_date.isoformat(),
        "format": r.format,
        "body": r.body,
        "body_json": r.body_json,
    }
