from __future__ import annotations

import hashlib
from pathlib import Path

from sku_intel.config import get_settings


def raw_html_dir() -> Path:
    s = get_settings()
    d = s.data_dir / s.raw_html_subdir
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_raw_html(*, company_slug: str, url: str, html: str) -> str:
    """Write HTML to data/raw_html/... Return relative path for DB storage."""
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    safe_slug = company_slug.replace("/", "_")
    path = raw_html_dir() / safe_slug / f"{digest}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
    try:
        rel = path.relative_to(Path.cwd())
        return str(rel)
    except ValueError:
        return str(path)
