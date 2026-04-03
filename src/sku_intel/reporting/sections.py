from __future__ import annotations

from collections import Counter
from decimal import Decimal
from typing import Any


def section_active_categories(snapshots: list[Any]) -> str:
    cats = Counter((s.category or "unknown") for s in snapshots)
    lines = ["- Raw category labels (from retailer, not yet harmonized across sites):"]
    for k, v in cats.most_common(12):
        lines.append(f"  - {k}: {v}")
    return "\n".join(lines) if cats else "- No category labels captured."


def section_assortment_breadth(snapshots: list[Any]) -> str:
    n = len(snapshots)
    subs = Counter((s.subcategory or "(none)") for s in snapshots)
    lines = [f"- Visible product rows in crawl: **{n}**", "- Subcategory / breadcrumb slice (if present):"]
    for k, v in subs.most_common(8):
        lines.append(f"  - {k}: {v}")
    return "\n".join(lines)


def section_price_architecture(snapshots: list[Any]) -> str:
    prices = [s.current_price for s in snapshots if s.current_price is not None]
    if not prices:
        return "- No prices captured in this snapshot."
    decs = sorted(Decimal(str(p)) for p in prices)
    lo, hi = decs[0], decs[-1]
    mid = decs[len(decs) // 2]
    promo_n = sum(1 for s in snapshots if getattr(s, "promo_flag", False))
    return "\n".join(
        [
            f"- Price range: £{lo} – £{hi} (median £{mid}).",
            f"- Rows flagged promo/discount: **{promo_n}** (see extraction rules; verify on site).",
        ]
    )


def section_materials(snapshots: list[Any]) -> str:
    fibres: Counter[str] = Counter()
    for s in snapshots:
        mn = getattr(s, "material_normalized", None)
        if isinstance(mn, dict):
            for f in mn.get("fibres") or []:
                fibres[str(f)] += 1
    if not fibres:
        return "- No normalized material fibres extracted (expand PDP parsing or synonyms)."
    lines = ["- Dominant fibres (from normalized material hints):"]
    for k, v in fibres.most_common(10):
        lines.append(f"  - {k}: {v}")
    return "\n".join(lines)


def section_stock_discount_signals(snapshots: list[Any]) -> str:
    stock = Counter((s.stock_status or "unknown") for s in snapshots)
    lines = ["- Normalized stock status counts:"]
    for k, v in stock.most_common():
        lines.append(f"  - {k}: {v}")
    return "\n".join(lines)


def section_recent_changes(events: list[Any], limit: int = 40) -> str:
    if not events:
        return "- No diff events computed for this period (need two snapshot days)."
    lines = [f"- Showing up to **{limit}** events:"]
    for e in events[:limit]:
        p = e.payload or {}
        url = p.get("product_url", "")
        lines.append(f"  - `{e.event_type}` — {e.identity_key[:12]}… — {url}")
    return "\n".join(lines)


def section_inference_stub(events: list[Any], snapshots: list[Any]) -> str:
    """Clearly labeled inference — grounded only in listed signals."""
    parts = [
        "### Inferences (hypotheses, not facts)",
        "The following are **possible** account angles from the signals above; confirm on calls.",
    ]
    adds = sum(1 for e in events if getattr(e, "event_type", "") == "sku_added")
    oos = sum(1 for e in events if getattr(e, "event_type", "") == "stockout_started")
    drops = sum(1 for e in events if getattr(e, "event_type", "") == "price_drop")
    if adds:
        parts.append(f"- **Range expansion signal**: {adds} SKU(s) appeared vs prior day — buyer may be filling gaps or testing new lines.")
    if drops:
        parts.append(f"- **Promotional pressure**: {drops} price drop(s) — possible clearance or competitive response.")
    if oos:
        parts.append(f"- **Availability risk**: {oos} stockout(s) started — worth checking supply or allocation.")
    if not (adds or drops or oos):
        parts.append("- No strong directional event cluster in this diff window.")
    parts.append(f"- Assortment breadth (rows): **{len(snapshots)}**.")
    return "\n".join(parts)
