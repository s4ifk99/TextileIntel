from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from sku_intel.crawler.common.identity import compute_identity_key
from sku_intel.normalization.categories import normalize_category_path
from sku_intel.normalization.colours import colour_family
from sku_intel.normalization.materials import normalize_material
from sku_intel.normalization.schemas import NormalizedProductSnapshot
from sku_intel.normalization.stock import normalize_stock


def _dec(v: Any) -> Decimal | None:
    if v is None:
        return None
    if isinstance(v, Decimal):
        return v
    try:
        return Decimal(str(v).replace(",", "").strip())
    except Exception:
        return None


def _int(v: Any) -> int | None:
    if v is None:
        return None
    try:
        return int(str(v).replace(",", "").strip())
    except Exception:
        return None


def normalize_raw_product(
    raw: dict[str, Any],
    *,
    company_slug: str,
    crawl_date: date,
) -> NormalizedProductSnapshot:
    """Convert crawler raw dict into NormalizedProductSnapshot."""
    url = str(raw["product_url"])
    sku_key = raw.get("sku_key")
    if isinstance(sku_key, str):
        sku_key = sku_key.strip() or None
    else:
        sku_key = None

    stock_raw = raw.get("stock_status")
    stock_state = normalize_stock(stock_raw if isinstance(stock_raw, str) else None)

    cat = raw.get("category")
    sub = raw.get("subcategory")
    cat_s = cat if isinstance(cat, str) else None
    sub_s = sub if isinstance(sub, str) else None
    _ = normalize_category_path(cat_s, sub_s)

    mat_raw = raw.get("material_raw")
    mat_s = mat_raw if isinstance(mat_raw, str) else None
    col_raw = raw.get("colour_raw")
    col_s = col_raw if isinstance(col_raw, str) else None

    badges = raw.get("badges")
    badge_list: list[str] | None = None
    if isinstance(badges, list):
        badge_list = [str(b) for b in badges]
    elif isinstance(badges, str) and badges.strip():
        badge_list = [badges.strip()]

    key_claims = raw.get("key_claims")
    claims_list: list[str] | None = None
    if isinstance(key_claims, list):
        claims_list = [str(c) for c in key_claims]

    identity_key = compute_identity_key(url, sku_key)

    return NormalizedProductSnapshot(
        company_slug=company_slug,
        crawl_date=crawl_date,
        identity_key=identity_key,
        product_url=url,
        sku_key=sku_key,
        title=raw.get("title") if isinstance(raw.get("title"), str) else None,
        category=cat_s,
        subcategory=sub_s,
        brand=raw.get("brand") if isinstance(raw.get("brand"), str) else None,
        current_price=_dec(raw.get("current_price")),
        previous_price=_dec(raw.get("previous_price")),
        promo_flag=bool(raw.get("promo_flag", False)),
        stock_status=stock_state.value,
        material_raw=mat_s,
        material_normalized=normalize_material(mat_s),
        colour_raw=col_s,
        colour_family=colour_family(col_s),
        size_variants=raw.get("size_variants") if isinstance(raw.get("size_variants"), list) else None,
        colour_variants=raw.get("colour_variants")
        if isinstance(raw.get("colour_variants"), list)
        else None,
        rating=_dec(raw.get("rating")),
        review_count=_int(raw.get("review_count")),
        badges=badge_list,
        description=raw.get("description") if isinstance(raw.get("description"), str) else None,
        key_claims=claims_list,
        raw_html_path=raw.get("raw_html_path") if isinstance(raw.get("raw_html_path"), str) else None,
        raw_payload_ref=raw.get("raw_payload_ref")
        if isinstance(raw.get("raw_payload_ref"), str)
        else None,
    )
