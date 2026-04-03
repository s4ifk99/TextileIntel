"""Stable per-product identity for diffing and storage.

Prefer explicit sku_key from the retailer when available; otherwise derive from canonical URL
so the same PDP does not appear as multiple SKUs when the site does not expose an ID.
"""

from __future__ import annotations

import hashlib
from urllib.parse import urlparse, urlunparse


def canonical_product_url(url: str) -> str:
    p = urlparse(url.strip())
    scheme = (p.scheme or "https").lower()
    netloc = p.netloc.lower()
    path = p.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((scheme, netloc, path, "", "", ""))


def compute_identity_key(product_url: str, sku_key: str | None) -> str:
    if sku_key and sku_key.strip():
        return sku_key.strip()
    c = canonical_product_url(product_url)
    return hashlib.sha256(c.encode("utf-8")).hexdigest()
