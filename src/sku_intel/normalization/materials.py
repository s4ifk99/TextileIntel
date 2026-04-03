from __future__ import annotations

import re
from typing import Any


def normalize_material(raw: str | None) -> dict[str, Any] | None:
    """Map free-text material strings to a small structured representation."""
    if not raw or not raw.strip():
        return None
    text = raw.strip().lower()
    fibres: list[str] = []
    if re.search(r"\bcotton\b", text):
        fibres.append("cotton")
    if re.search(r"\bpolycotton\b|\bpoly[- ]?cotton\b", text):
        fibres.append("polycotton")
    if re.search(r"\bpolyester\b|\bmicrofibre\b|\bmicrofiber\b", text):
        fibres.append("polyester")
    if re.search(r"\blinen\b", text):
        fibres.append("linen")
    if re.search(r"\bwool\b", text):
        fibres.append("wool")
    if re.search(r"\bsilk\b", text):
        fibres.append("silk")
    if re.search(r"\bbamboo\b", text):
        fibres.append("bamboo")
    if re.search(r"\bviscose\b|\brayon\b|\bmodal\b|\btencel\b|\blyocell\b", text):
        fibres.append("cellulosic")
    if re.search(r"\bvelvet\b", text):
        fibres.append("velvet")
    if not fibres:
        return {"label": raw.strip(), "fibres": [], "confidence": "low"}
    return {"label": raw.strip(), "fibres": fibres, "confidence": "medium"}
