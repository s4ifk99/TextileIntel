from __future__ import annotations

from datetime import date
from typing import Any


def _price(p: Any) -> str | None:
    if p is None:
        return None
    return str(p)


def build_company_json_report(
    *,
    company_name: str,
    company_slug: str,
    report_date: date,
    snapshots: list[Any],
    events: list[Any],
    prev_date: date | None,
) -> dict[str, Any]:
    return {
        "company_name": company_name,
        "company_slug": company_slug,
        "report_date": report_date.isoformat(),
        "prior_snapshot_date": prev_date.isoformat() if prev_date else None,
        "snapshot_count": len(snapshots),
        "event_count": len(events),
        "snapshots_sample": [
            {
                "identity_key": s.identity_key,
                "product_url": s.product_url,
                "title": s.title,
                "current_price": _price(getattr(s, "current_price", None)),
                "stock_status": s.stock_status,
                "promo_flag": bool(getattr(s, "promo_flag", False)),
            }
            for s in snapshots[:50]
        ],
        "events_sample": [
            {
                "event_type": e.event_type,
                "identity_key": e.identity_key,
                "payload": e.payload,
            }
            for e in events[:100]
        ],
    }
