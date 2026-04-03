from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class NormalizedProductSnapshot(BaseModel):
    """Site-agnostic snapshot after normalization (maps to DB row)."""

    company_slug: str
    crawl_date: date
    identity_key: str
    product_url: str
    sku_key: str | None = None

    title: str | None = None
    category: str | None = None
    subcategory: str | None = None
    brand: str | None = None

    current_price: Decimal | None = None
    previous_price: Decimal | None = None
    promo_flag: bool = False

    stock_status: str = Field(description="Normalized StockState value")

    material_raw: str | None = None
    material_normalized: dict[str, Any] | None = None
    colour_raw: str | None = None
    colour_family: str | None = None

    size_variants: list[Any] | None = None
    colour_variants: list[Any] | None = None

    rating: Decimal | None = None
    review_count: int | None = None

    badges: list[str] | None = None
    description: str | None = None
    key_claims: list[str] | None = None

    raw_html_path: str | None = None
    raw_payload_ref: str | None = None

    def to_db_row(self) -> dict[str, Any]:
        return {
            "identity_key": self.identity_key,
            "product_url": self.product_url,
            "sku_key": self.sku_key,
            "title": self.title,
            "category": self.category,
            "subcategory": self.subcategory,
            "brand": self.brand,
            "current_price": self.current_price,
            "previous_price": self.previous_price,
            "promo_flag": self.promo_flag,
            "stock_status": self.stock_status,
            "material_raw": self.material_raw,
            "material_normalized": self.material_normalized,
            "colour_raw": self.colour_raw,
            "colour_family": self.colour_family,
            "size_variants": self.size_variants,
            "colour_variants": self.colour_variants,
            "rating": self.rating,
            "review_count": self.review_count,
            "badges": self.badges,
            "description": self.description,
            "key_claims": self.key_claims,
            "raw_html_path": self.raw_html_path,
            "raw_payload_ref": self.raw_payload_ref,
        }
