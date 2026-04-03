"""Reusable ingest → diff → report steps for CLI and cron."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy.orm import Session

from sku_intel.crawler.sites.registry import get_adapter
from sku_intel.db.models import ProductEvent
from sku_intel.db.repositories import (
    add_events,
    get_company_by_slug,
    get_events_for_snapshot_day,
    get_snapshots_for_day,
    latest_snapshot_date,
    upsert_report,
    upsert_snapshots,
)
from sku_intel.intelligence.diff import diff_snapshot_rows
from sku_intel.normalization.pipeline import normalize_raw_product
from sku_intel.reporting.json_export import build_company_json_report
from sku_intel.reporting.markdown import build_company_markdown_report

logger = logging.getLogger(__name__)


@dataclass
class IngestResult:
    urls_discovered: int
    rows_upserted: int


@dataclass(frozen=True)
class IngestProgress:
    """Progress events for long-running ingest (UI or CLI).

    * ``discover_start`` / ``discover_done`` — listing crawl; ``completed``/``total`` are URL count after ``discover_done``.
    * ``extract`` — one event per finished product; ``completed`` in ``1..total``.
    * ``upsert`` — DB write starting (``completed``/``total`` echo URL count).
    * ``done`` — finished successfully.
    """

    phase: str
    completed: int
    total: int


IngestProgressCallback = Callable[[IngestProgress], None]


@dataclass
class DiffResult:
    skipped_reason: str | None
    events_written: int


def run_ingest(
    session: Session,
    company_slug: str,
    crawl_date: date,
    *,
    limit: int | None = None,
    on_progress: IngestProgressCallback | None = None,
) -> IngestResult:
    def _emit(phase: str, completed: int, total: int) -> None:
        if on_progress is not None:
            on_progress(IngestProgress(phase=phase, completed=completed, total=total))

    adapter = get_adapter(company_slug)
    if not adapter:
        raise ValueError(f"No site adapter for {company_slug!r}")
    co = get_company_by_slug(session, company_slug)
    if not co:
        raise ValueError("Company not in DB; run seed-companies first.")
    if not co.is_active:
        raise ValueError("Company is inactive.")

    _emit("discover_start", 0, 0)
    discovery = adapter.make_discovery(co.crawler_config)
    urls = discovery.discover_product_urls()
    if limit is not None:
        urls = urls[:limit]
    n_urls = len(urls)
    _emit("discover_done", n_urls, n_urls)

    extract = adapter.make_extract(co.crawler_config)
    rows: list[dict[str, Any]] = []
    for i, url in enumerate(urls):
        try:
            raw = extract.extract_product(url)
            snap = normalize_raw_product(raw, company_slug=company_slug, crawl_date=crawl_date)
            rows.append(snap.to_db_row())
        except Exception as e:
            logger.warning("Extract failed %s: %s", url, e)
        _emit("extract", i + 1, n_urls)

    _emit("upsert", n_urls, n_urls)
    n = upsert_snapshots(session, co.id, crawl_date, rows)
    _emit("done", n_urls, n_urls)
    return IngestResult(urls_discovered=n_urls, rows_upserted=n)


def run_diff(session: Session, company_slug: str, crawl_date: date) -> DiffResult:
    co = get_company_by_slug(session, company_slug)
    if not co:
        raise ValueError("Company not found.")
    prev_d = latest_snapshot_date(session, co.id, before=crawl_date)
    if prev_d is None:
        return DiffResult(skipped_reason="no prior snapshot day to compare", events_written=0)
    curr_snaps = list(get_snapshots_for_day(session, co.id, crawl_date))
    if not curr_snaps:
        return DiffResult(skipped_reason=f"no snapshots for {crawl_date}", events_written=0)
    prev_snaps = list(get_snapshots_for_day(session, co.id, prev_d))
    drafts = diff_snapshot_rows(prev_snaps, curr_snaps)
    events = [
        ProductEvent(
            company_id=co.id,
            event_type=e.event_type.value,
            sku_key=e.sku_key,
            identity_key=e.identity_key,
            from_snapshot_id=e.from_snapshot_id,
            to_snapshot_id=e.to_snapshot_id,
            payload=e.payload,
        )
        for e in drafts
    ]
    add_events(session, events)
    return DiffResult(skipped_reason=None, events_written=len(events))


def run_report(session: Session, company_slug: str, report_date: date) -> str:
    co = get_company_by_slug(session, company_slug)
    if not co:
        raise ValueError("Company not found.")
    snaps = list(get_snapshots_for_day(session, co.id, report_date))
    events = list(get_events_for_snapshot_day(session, co.id, report_date))
    prev_d = latest_snapshot_date(session, co.id, before=report_date)
    md = build_company_markdown_report(
        company_name=co.name,
        company_slug=co.slug,
        report_date=report_date,
        snapshots=snaps,
        events=events,
        prev_date=prev_d,
    )
    js = build_company_json_report(
        company_name=co.name,
        company_slug=co.slug,
        report_date=report_date,
        snapshots=snaps,
        events=events,
        prev_date=prev_d,
    )
    upsert_report(session, company_id=co.id, report_date=report_date, format="markdown", body=md)
    upsert_report(session, company_id=co.id, report_date=report_date, format="json", body_json=js)
    return md
