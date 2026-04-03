from __future__ import annotations

import logging
import time
from datetime import date
from typing import Any

import typer

import sku_intel.crawler.sites.dunelm  # noqa: F401 — register site
from sku_intel.crawler.sites.registry import get_adapter
from sku_intel.db.repositories import get_company_by_slug, list_companies, upsert_company
from sku_intel.db.session import session_scope
from sku_intel.workers.pipeline import IngestProgress, run_diff, run_ingest, run_report

app = typer.Typer(help="SKU Intel worker CLI")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

COMPANY_SEEDS: list[tuple[str, str, str, bool, dict[str, Any] | None]] = [
    ("dunelm", "Dunelm", "https://www.dunelm.com/", True, None),
    ("argos", "Argos", "https://www.argos.co.uk/", False, None),
    ("marks-and-spencer", "Marks & Spencer", "https://www.marksandspencer.com/", False, None),
    ("asda", "Asda", "https://groceries.asda.com/", False, None),
    ("secret-linen-store", "Secret Linen Store", "https://www.secretlinenstore.com/", False, None),
    ("dreams", "Dreams", "https://www.dreams.co.uk/", False, None),
]


@app.command("seed-companies")
def seed_companies() -> None:
    with session_scope() as session:
        for slug, name, base_url, active, cfg in COMPANY_SEEDS:
            upsert_company(session, slug=slug, name=name, base_url=base_url, is_active=active, crawler_config=cfg)
    typer.echo(f"Seeded {len(COMPANY_SEEDS)} companies.")


@app.command()
def ingest(
    company: str = typer.Option(..., "--company", "-c", help="Company slug, e.g. dunelm"),
    crawl_date: str = typer.Option(..., "--date", "-d", help="ISO date YYYY-MM-DD"),
    limit: int | None = typer.Option(None, "--limit", "-l", help="Max products to fetch"),
    progress: bool = typer.Option(False, "--progress", "-p", help="Print progress and rough ETA to stderr"),
) -> None:
    d = date.fromisoformat(crawl_date)
    if not get_adapter(company):
        typer.echo(f"No site adapter registered for {company!r}", err=True)
        raise typer.Exit(code=1)

    extract_started: float | None = None

    def on_progress(p: IngestProgress) -> None:
        nonlocal extract_started
        if p.phase == "discover_start":
            typer.echo("discover: listing pages…", err=True)
        elif p.phase == "discover_done":
            typer.echo(f"discover: {p.completed} product URLs", err=True)
            extract_started = time.monotonic()
        elif p.phase == "extract" and p.total > 0:
            if extract_started is None:
                extract_started = time.monotonic()
            if p.completed == p.total or p.completed % max(1, p.total // 20) == 0 or p.completed <= 3:
                eta_s = None
                if extract_started is not None and p.completed >= 2:
                    elapsed = time.monotonic() - extract_started
                    rate = p.completed / elapsed
                    if rate > 0:
                        eta_s = (p.total - p.completed) / rate
                eta_txt = f" ~{int(eta_s)}s left" if eta_s is not None else ""
                typer.echo(f"extract: {p.completed}/{p.total}{eta_txt}", err=True)
        elif p.phase == "upsert":
            typer.echo("upsert: writing snapshots…", err=True)
        elif p.phase == "done":
            typer.echo("done.", err=True)

    with session_scope() as session:
        try:
            r = run_ingest(
                session,
                company,
                d,
                limit=limit,
                on_progress=on_progress if progress else None,
            )
        except ValueError as e:
            typer.echo(str(e), err=True)
            raise typer.Exit(code=1)
    typer.echo(f"Discovered {r.urls_discovered} product URLs.")
    typer.echo(f"Upserted {r.rows_upserted} snapshot rows for {company} on {d}.")


@app.command()
def diff(
    company: str = typer.Option(..., "--company", "-c"),
    crawl_date: str = typer.Option(..., "--date", "-d"),
) -> None:
    d = date.fromisoformat(crawl_date)
    with session_scope() as session:
        co = get_company_by_slug(session, company)
        if not co:
            typer.echo("Company not found.", err=True)
            raise typer.Exit(code=1)
        res = run_diff(session, company, d)
    if res.skipped_reason:
        typer.echo(f"Diff skipped: {res.skipped_reason}.")
        raise typer.Exit(code=0)
    typer.echo(f"Recorded {res.events_written} events.")


@app.command()
def report(
    company: str = typer.Option(..., "--company", "-c"),
    report_date: str = typer.Option(..., "--date", "-d"),
) -> None:
    d = date.fromisoformat(report_date)
    with session_scope() as session:
        co = get_company_by_slug(session, company)
        if not co:
            typer.echo("Company not found.", err=True)
            raise typer.Exit(code=1)
        md = run_report(session, company, d)
    typer.echo(md[:2000])
    if len(md) > 2000:
        typer.echo("\n... (truncated in terminal; full body in DB) ...")


@app.command()
def daily(
    crawl_date: str | None = typer.Option(
        None,
        "--date",
        "-d",
        help="Crawl/report date YYYY-MM-DD (default: today in local time)",
    ),
    limit: int | None = typer.Option(None, "--limit", "-l", help="Max products per company (optional)"),
    company: str | None = typer.Option(
        None,
        "--company",
        "-c",
        help="Only this slug (default: all active companies with a site adapter)",
    ),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Less console output (for cron)"),
) -> None:
    """Run ingest → diff → report for each target company (intended for daily cron)."""
    if quiet:
        logging.getLogger().setLevel(logging.WARNING)
        logger.setLevel(logging.WARNING)

    d = date.fromisoformat(crawl_date) if crawl_date else date.today()

    with session_scope() as session:
        companies = list(list_companies(session, active_only=True))
    if company:
        companies = [c for c in companies if c.slug == company]
        if not companies:
            typer.echo(f"No active company {company!r}.", err=True)
            raise typer.Exit(code=1)

    exit_code = 0
    for co in companies:
        slug = co.slug
        if not get_adapter(slug):
            if not quiet:
                typer.echo(f"skip {slug} (no site adapter)")
            continue
        if not quiet:
            typer.echo(f"=== {slug} @ {d} ===")
        try:
            with session_scope() as session:
                ing = run_ingest(session, slug, d, limit=limit)
            if not quiet:
                typer.echo(f"  ingest: {ing.rows_upserted} rows from {ing.urls_discovered} URLs")
        except Exception as e:
            logger.exception("ingest failed for %s", slug)
            typer.echo(f"  ingest FAILED: {e}", err=True)
            exit_code = 1
            continue

        with session_scope() as session:
            dr = run_diff(session, slug, d)
        if not quiet:
            if dr.skipped_reason:
                typer.echo(f"  diff: skipped ({dr.skipped_reason})")
            else:
                typer.echo(f"  diff: {dr.events_written} events")

        try:
            with session_scope() as session:
                run_report(session, slug, d)
        except Exception as e:
            logger.exception("report failed for %s", slug)
            typer.echo(f"  report FAILED: {e}", err=True)
            exit_code = 1
            continue
        if not quiet:
            typer.echo("  report: stored markdown + json")

    raise typer.Exit(code=exit_code)


def run_cli() -> None:
    app()


if __name__ == "__main__":
    run_cli()
