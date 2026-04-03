from __future__ import annotations

import re
from enum import StrEnum


class HomeTextilesCategory(StrEnum):
    bedding = "bedding"
    towels = "towels"
    bedroom_accessories = "bedroom_accessories"
    other = "other"


_RULES: list[tuple[re.Pattern[str], HomeTextilesCategory]] = [
    (re.compile(r"\btowel\b|\bbath sheet\b|\bhand towel\b|\bbeach towel\b", re.I), HomeTextilesCategory.towels),
    (re.compile(r"\bduvet\b|\bpillow\b|\bbedding\b|\bsheet\b|\bbedspread\b|\bquilt\b|\bthrow\b", re.I), HomeTextilesCategory.bedding),
    (re.compile(r"\bcushion\b|\brug\b|\bbedside\b|\blamp\b|\bwardrobe\b", re.I), HomeTextilesCategory.bedroom_accessories),
]


def normalize_category_path(category: str | None, subcategory: str | None) -> HomeTextilesCategory:
    blob = f"{category or ''} {subcategory or ''}".strip().lower()
    if not blob:
        return HomeTextilesCategory.other
    for pattern, cat in _RULES:
        if pattern.search(blob):
            return cat
    return HomeTextilesCategory.other
