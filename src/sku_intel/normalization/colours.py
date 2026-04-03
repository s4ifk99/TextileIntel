from __future__ import annotations

import re

# Roll-up tokens → canonical family labels
_COLOUR_FAMILIES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bwhite\b|\bivory\b|\boyster\b|\bchalk\b", re.I), "white_neutral"),
    (re.compile(r"\bblack\b|\bcharcoal\b|\bslate\b|\bgraphite\b", re.I), "black_grey"),
    (re.compile(r"\bgrey\b|\bgray\b|\bsilver\b|\bpebble\b", re.I), "grey_silver"),
    (re.compile(r"\bnavy\b|\bindigo\b|\bmidnight\b", re.I), "blue"),
    (re.compile(r"\bblue\b|\baqua\b|\bteal\b|\bturquoise\b", re.I), "blue"),
    (re.compile(r"\bgreen\b|\bolive\b|\bsage\b|\bforest\b", re.I), "green"),
    (re.compile(r"\byellow\b|\bmustard\b|\bochre\b", re.I), "yellow_gold"),
    (re.compile(r"\bgold\b|\bbronze\b|\bcopper\b", re.I), "metallic_warm"),
    (re.compile(r"\bred\b|\burgundy\b|\bwine\b|\bberry\b", re.I), "red_pink"),
    (re.compile(r"\bpink\b|\bblush\b|\brose\b", re.I), "red_pink"),
    (re.compile(r"\borange\b|\bcoral\b|\bterracotta\b", re.I), "orange_coral"),
    (re.compile(r"\bpurple\b|\blilac\b|\bplum\b|\bmauve\b", re.I), "purple"),
    (re.compile(r"\bbeige\b|\bstone\b|\bsand\b|\bnatural\b|\becru\b", re.I), "neutral_warm"),
    (re.compile(r"\bbrown\b|\btan\b|\bcocoa\b|\bmocha\b", re.I), "brown"),
    (re.compile(r"\bmult(i)?[- ]?colou?r\b|\bprint\b|\bpatterned\b", re.I), "multi"),
]


def colour_family(raw: str | None) -> str | None:
    if not raw or not raw.strip():
        return None
    text = raw.strip()
    for pattern, family in _COLOUR_FAMILIES:
        if pattern.search(text):
            return family
    return "other"
