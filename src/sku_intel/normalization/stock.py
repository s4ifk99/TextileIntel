from __future__ import annotations

import re
from enum import StrEnum


class StockState(StrEnum):
    in_stock = "in_stock"
    low_stock = "low_stock"
    out_of_stock = "out_of_stock"
    unknown = "unknown"
    pre_order = "pre_order"


_SYNONYMS: list[tuple[re.Pattern[str], StockState]] = [
    (re.compile(r"\bout of stock\b|\bsold out\b|\bunavailable\b|\bcurrently unavailable\b", re.I), StockState.out_of_stock),
    (re.compile(r"\blow stock\b|\bonly \d+ left\b|\blast few\b", re.I), StockState.low_stock),
    (re.compile(r"\bin stock\b|\badd to (?:basket|bag|trolley)\b|\bavailable\b", re.I), StockState.in_stock),
    (re.compile(r"\bpre[- ]?order\b|\bcoming soon\b", re.I), StockState.pre_order),
]


def normalize_stock(raw: str | None) -> StockState:
    if not raw or not raw.strip():
        return StockState.unknown
    text = raw.strip().lower()
    for pattern, state in _SYNONYMS:
        if pattern.search(text):
            return state
    return StockState.unknown
