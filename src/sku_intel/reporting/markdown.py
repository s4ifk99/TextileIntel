from __future__ import annotations

from datetime import date
from typing import Any

from sku_intel.reporting import sections


def build_company_markdown_report(
    *,
    company_name: str,
    company_slug: str,
    report_date: date,
    snapshots: list[Any],
    events: list[Any],
    prev_date: date | None,
) -> str:
    header = "\n".join(
        [
            f"# {company_name} — assortment snapshot",
            "",
            f"- **Company**: `{company_slug}`",
            f"- **Report date**: {report_date.isoformat()}",
            f"- **Compared to prior snapshot**: {prev_date.isoformat() if prev_date else 'n/a'}",
            "",
            "## 1. Active categories (raw labels)",
            sections.section_active_categories(snapshots),
            "",
            "## 2. Assortment breadth",
            sections.section_assortment_breadth(snapshots),
            "",
            "## 3. Price architecture",
            sections.section_price_architecture(snapshots),
            "",
            "## 4. Materials",
            sections.section_materials(snapshots),
            "",
            "## 5. Stock and discount signals",
            sections.section_stock_discount_signals(snapshots),
            "",
            "## 6. What changed (events)",
            sections.section_recent_changes(events),
            "",
            "## 7. Buyer priorities (inference)",
            sections.section_inference_stub(events, snapshots),
            "",
            "---",
            "*Facts are from captured snapshots and diff rules; inferences are labeled as hypotheses.*",
        ]
    )
    return header
