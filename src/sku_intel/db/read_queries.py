"""Read-only queries for dashboards and Streamlit UI.

Integration with PostgreSQL (JSONB paths, date casts on timestamptz) is covered manually
or via the Streamlit app; unit tests focus on deterministic helpers like `talking_points`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from sqlalchemy import Date, cast, func, or_, select
from sqlalchemy.orm import Session

from sku_intel.db.models import Company, CompanyReport, ProductEvent, ProductSnapshot


def list_crawl_dates(session: Session, company_id: int) -> list[date]:
    q = (
        select(ProductSnapshot.crawl_date)
        .where(ProductSnapshot.company_id == company_id)
        .distinct()
        .order_by(ProductSnapshot.crawl_date.desc())
    )
    return list(session.scalars(q).all())


def snapshot_daily_counts(
    session: Session, company_id: int, start: date, end: date
) -> list[tuple[date, int]]:
    q = (
        select(ProductSnapshot.crawl_date, func.count().label("cnt"))
        .where(
            ProductSnapshot.company_id == company_id,
            ProductSnapshot.crawl_date >= start,
            ProductSnapshot.crawl_date <= end,
        )
        .group_by(ProductSnapshot.crawl_date)
        .order_by(ProductSnapshot.crawl_date.asc())
    )
    rows = session.execute(q).all()
    return [(r[0], int(r[1])) for r in rows]


@dataclass
class BrowseFilters:
    category: str | None = None
    stock_status: str | None = None
    colour_family: str | None = None
    price_min: Decimal | None = None
    price_max: Decimal | None = None
    title_contains: str | None = None
    material_contains: str | None = None


def snapshots_for_browse(
    session: Session,
    company_id: int,
    crawl_date: date,
    filters: BrowseFilters | None = None,
    limit: int = 5000,
) -> Sequence[ProductSnapshot]:
    q = select(ProductSnapshot).where(
        ProductSnapshot.company_id == company_id,
        ProductSnapshot.crawl_date == crawl_date,
    )
    f = filters or BrowseFilters()
    if f.category:
        q = q.where(ProductSnapshot.category.ilike(f"%{f.category}%"))
    if f.stock_status:
        q = q.where(ProductSnapshot.stock_status == f.stock_status)
    if f.colour_family:
        q = q.where(ProductSnapshot.colour_family == f.colour_family)
    if f.price_min is not None:
        q = q.where(ProductSnapshot.current_price >= f.price_min)
    if f.price_max is not None:
        q = q.where(ProductSnapshot.current_price <= f.price_max)
    if f.title_contains:
        q = q.where(ProductSnapshot.title.ilike(f"%{f.title_contains}%"))
    if f.material_contains:
        pat = f"%{f.material_contains}%"
        q = q.where(
            or_(
                ProductSnapshot.material_raw.ilike(pat),
                ProductSnapshot.material_normalized["label"].as_string().ilike(pat),
            )
        )
    q = q.order_by(ProductSnapshot.title.nulls_last()).limit(limit)
    return session.scalars(q).all()


def events_in_range(
    session: Session,
    company_id: int,
    start: date,
    end: date,
    limit: int = 5000,
) -> Sequence[ProductEvent]:
    """Events whose calendar date (UTC) falls in [start, end] inclusive."""
    q = (
        select(ProductEvent)
        .where(ProductEvent.company_id == company_id)
        .where(cast(ProductEvent.detected_at, Date) >= start)
        .where(cast(ProductEvent.detected_at, Date) <= end)
        .order_by(ProductEvent.detected_at.desc())
        .limit(limit)
    )
    return session.scalars(q).all()


def event_type_counts_in_range(
    session: Session, company_id: int, start: date, end: date
) -> list[tuple[str, int]]:
    q = (
        select(ProductEvent.event_type, func.count().label("cnt"))
        .where(ProductEvent.company_id == company_id)
        .where(cast(ProductEvent.detected_at, Date) >= start)
        .where(cast(ProductEvent.detected_at, Date) <= end)
        .group_by(ProductEvent.event_type)
        .order_by(func.count().desc())
    )
    return [(str(r[0]), int(r[1])) for r in session.execute(q).all()]


def get_report(
    session: Session, company_id: int, report_date: date, format: str
) -> CompanyReport | None:
    return session.scalar(
        select(CompanyReport).where(
            CompanyReport.company_id == company_id,
            CompanyReport.report_date == report_date,
            CompanyReport.format == format,
        )
    )


def list_report_dates(session: Session, company_id: int, format: str = "markdown") -> list[date]:
    q = (
        select(CompanyReport.report_date)
        .where(CompanyReport.company_id == company_id, CompanyReport.format == format)
        .distinct()
        .order_by(CompanyReport.report_date.desc())
    )
    return list(session.scalars(q).all())


def get_company_by_id(session: Session, company_id: int) -> Company | None:
    return session.get(Company, company_id)


def distinct_column_values(
    session: Session,
    company_id: int,
    crawl_date: date,
    column_name: str,
) -> list[str]:
    col = getattr(ProductSnapshot, column_name)
    q = (
        select(col)
        .where(
            ProductSnapshot.company_id == company_id,
            ProductSnapshot.crawl_date == crawl_date,
            col.isnot(None),
        )
        .distinct()
        .order_by(col)
    )
    return [str(r[0]) for r in session.execute(q).all() if r[0] is not None and str(r[0]).strip()]


def snapshot_overview_stats(
    session: Session, company_id: int, crawl_date: date
) -> dict[str, Any]:
    """Aggregate stats for one crawl day (Python-side for clarity)."""
    snaps = list(
        session.scalars(
            select(ProductSnapshot).where(
                ProductSnapshot.company_id == company_id,
                ProductSnapshot.crawl_date == crawl_date,
            )
        ).all()
    )
    n = len(snaps)
    prices = [s.current_price for s in snaps if s.current_price is not None]
    prices_dec = sorted(prices, key=lambda x: Decimal(str(x)))
    median: Decimal | None = None
    if prices_dec:
        mid = len(prices_dec) // 2
        if len(prices_dec) % 2:
            median = Decimal(str(prices_dec[mid]))
        else:
            median = (Decimal(str(prices_dec[mid - 1])) + Decimal(str(prices_dec[mid]))) / 2
    promo_n = sum(1 for s in snaps if s.promo_flag)
    stock_counts: dict[str, int] = {}
    for s in snaps:
        k = s.stock_status or "unknown"
        stock_counts[k] = stock_counts.get(k, 0) + 1
    return {
        "snapshot_count": n,
        "median_price": median,
        "promo_count": promo_n,
        "promo_pct": (100.0 * promo_n / n) if n else 0.0,
        "stock_counts": stock_counts,
        "with_price_count": len(prices_dec),
    }
