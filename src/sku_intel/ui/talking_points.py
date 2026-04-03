"""Deterministic one-liners for sales conversations — stats only, no LLM."""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def talking_points_from_overview(stats: dict[str, Any]) -> list[str]:
    """Build short bullets from `snapshot_overview_stats` output."""
    lines: list[str] = []
    n = int(stats.get("snapshot_count") or 0)
    if n == 0:
        lines.append("No snapshot rows for this retailer and date — run `ingest` for that day.")
        return lines

    lines.append(f"Visible assortment in this crawl: **{n}** product row(s).")

    med = stats.get("median_price")
    if med is not None:
        lines.append(f"Median shelf price where captured: **£{Decimal(str(med)):.2f}**.")

    wp = int(stats.get("with_price_count") or 0)
    if wp < n:
        lines.append(f"Price captured on **{wp}** of **{n}** rows (others missing price in extract).")

    pct = float(stats.get("promo_pct") or 0.0)
    if pct > 0:
        lines.append(f"**{pct:.1f}%** of rows are flagged promotional (`promo_flag`) on this crawl.")

    stock = stats.get("stock_counts") or {}
    if stock:
        top = sorted(stock.items(), key=lambda x: -x[1])[:4]
        parts = [f"{k}: {v}" for k, v in top]
        lines.append("Stock status mix (normalized): " + "; ".join(parts) + ".")

    lines.append("_These lines restate captured data only — confirm on live site before quoting._")
    return lines
