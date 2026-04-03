from __future__ import annotations

from datetime import date
from typing import Any, Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from sku_intel.db.models import Company, CompanyReport, ProductEvent, ProductSnapshot


def get_company_by_slug(session: Session, slug: str) -> Company | None:
    return session.scalar(select(Company).where(Company.slug == slug))


def list_companies(session: Session, active_only: bool = True) -> Sequence[Company]:
    q = select(Company).order_by(Company.slug)
    if active_only:
        q = q.where(Company.is_active.is_(True))
    return session.scalars(q).all()


def upsert_company(
    session: Session,
    *,
    slug: str,
    name: str,
    base_url: str,
    is_active: bool = True,
    crawler_config: dict[str, Any] | None = None,
) -> Company:
    existing = get_company_by_slug(session, slug)
    if existing:
        existing.name = name
        existing.base_url = base_url
        existing.is_active = is_active
        if crawler_config is not None:
            existing.crawler_config = crawler_config
        session.flush()
        return existing
    c = Company(
        slug=slug,
        name=name,
        base_url=base_url,
        is_active=is_active,
        crawler_config=crawler_config,
    )
    session.add(c)
    session.flush()
    return c


def upsert_snapshots(
    session: Session,
    company_id: int,
    crawl_date: date,
    rows: list[dict[str, Any]],
) -> int:
    """Insert or update snapshots for (company_id, crawl_date, identity_key). Last write wins same day."""
    if not rows:
        return 0
    count = 0
    for row in rows:
        ik = row["identity_key"]
        existing = session.scalar(
            select(ProductSnapshot).where(
                ProductSnapshot.company_id == company_id,
                ProductSnapshot.crawl_date == crawl_date,
                ProductSnapshot.identity_key == ik,
            )
        )
        if existing:
            for key, value in row.items():
                setattr(existing, key, value)
        else:
            session.add(
                ProductSnapshot(company_id=company_id, crawl_date=crawl_date, **row),
            )
        count += 1
    return count


def get_snapshots_for_day(session: Session, company_id: int, crawl_date: date) -> Sequence[ProductSnapshot]:
    return session.scalars(
        select(ProductSnapshot).where(
            ProductSnapshot.company_id == company_id,
            ProductSnapshot.crawl_date == crawl_date,
        )
    ).all()


def latest_snapshot_date(session: Session, company_id: int, before: date | None = None) -> date | None:
    q = select(ProductSnapshot.crawl_date).where(ProductSnapshot.company_id == company_id)
    if before is not None:
        q = q.where(ProductSnapshot.crawl_date < before)
    q = q.order_by(ProductSnapshot.crawl_date.desc()).limit(1)
    row = session.scalar(q)
    return row


def add_events(session: Session, events: list[ProductEvent]) -> None:
    session.add_all(events)


def upsert_report(
    session: Session,
    *,
    company_id: int,
    report_date: date,
    format: str,
    body: str | None = None,
    body_json: dict[str, Any] | None = None,
) -> CompanyReport:
    existing = session.scalar(
        select(CompanyReport).where(
            CompanyReport.company_id == company_id,
            CompanyReport.report_date == report_date,
            CompanyReport.format == format,
        )
    )
    if existing:
        existing.body = body
        existing.body_json = body_json
        session.flush()
        return existing
    r = CompanyReport(
        company_id=company_id,
        report_date=report_date,
        format=format,
        body=body,
        body_json=body_json,
    )
    session.add(r)
    session.flush()
    return r


def get_events_for_snapshot_day(
    session: Session, company_id: int, crawl_date: date
) -> Sequence[ProductEvent]:
    snaps = get_snapshots_for_day(session, company_id, crawl_date)
    if not snaps:
        return []
    ids = [s.id for s in snaps]
    return session.scalars(
        select(ProductEvent).where(
            ProductEvent.company_id == company_id,
            or_(
                ProductEvent.to_snapshot_id.in_(ids),
                ProductEvent.from_snapshot_id.in_(ids),
            ),
        )
    ).all()


def get_latest_report(
    session: Session, company_id: int, format: str = "markdown"
) -> CompanyReport | None:
    return session.scalar(
        select(CompanyReport)
        .where(CompanyReport.company_id == company_id, CompanyReport.format == format)
        .order_by(CompanyReport.report_date.desc())
        .limit(1)
    )
