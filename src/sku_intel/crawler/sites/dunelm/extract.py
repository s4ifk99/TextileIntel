from __future__ import annotations

import json
import logging
import re
from typing import Any

from bs4 import BeautifulSoup

from sku_intel.crawler.common.http import build_client, fetch_text
from sku_intel.crawler.common.storage import write_raw_html

logger = logging.getLogger(__name__)


def _parse_ld_json_product(html: str) -> dict[str, Any] | None:
    soup = BeautifulSoup(html, "lxml")
    for script in soup.find_all("script", type=lambda t: t and "ld+json" in t):
        raw = script.string or script.get_text() or ""
        raw = raw.strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        candidates: list[dict[str, Any]] = []
        if isinstance(data, dict):
            candidates.append(data)
            graph = data.get("@graph")
            if isinstance(graph, list):
                for item in graph:
                    if isinstance(item, dict):
                        candidates.append(item)
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    candidates.append(item)
        for obj in candidates:
            types = obj.get("@type")
            tlist = types if isinstance(types, list) else [types] if types else []
            if any(str(t).lower() == "product" for t in tlist):
                return obj
    return None


def _first_price(offer: Any) -> tuple[str | None, str | None]:
    if offer is None:
        return None, None
    if isinstance(offer, list):
        for o in offer:
            p, c = _first_price(o)
            if p:
                return p, c
        return None, None
    if not isinstance(offer, dict):
        return None, None
    price = offer.get("price") or offer.get("lowPrice")
    currency = offer.get("priceCurrency")
    return (str(price) if price is not None else None, str(currency) if currency else None)


class DunelmExtract:
    def __init__(self, company_slug: str = "dunelm") -> None:
        self._company_slug = company_slug

    def extract_product(self, product_url: str) -> dict[str, Any]:
        with build_client() as client:
            html, _ = fetch_text(client, product_url)
        raw_path = write_raw_html(company_slug=self._company_slug, url=product_url, html=html)
        ld = _parse_ld_json_product(html)
        soup = BeautifulSoup(html, "lxml")

        title = None
        sku = None
        brand = None
        desc = None
        rating = None
        reviews = None
        current_price = None
        prev_price = None

        if ld:
            title = ld.get("name") if isinstance(ld.get("name"), str) else title
            sku = ld.get("sku") if isinstance(ld.get("sku"), str) else sku
            b = ld.get("brand")
            if isinstance(b, dict) and isinstance(b.get("name"), str):
                brand = b["name"]
            elif isinstance(b, str):
                brand = b
            desc = ld.get("description") if isinstance(ld.get("description"), str) else desc
            agg = ld.get("aggregateRating")
            if isinstance(agg, dict):
                rating = agg.get("ratingValue")
                reviews = agg.get("reviewCount") or agg.get("ratingCount")
            offer = ld.get("offers")
            p, _ = _first_price(offer)
            if p:
                current_price = p

        if not title:
            og = soup.find("meta", property="og:title")
            if og and og.get("content"):
                title = str(og["content"])

        if not current_price:
            price_el = soup.select_one('[data-testid="product-price"], [itemprop="price"]')
            if price_el:
                content = price_el.get("content") or price_el.get_text(strip=True)
                m = re.search(r"[\d.,]+", str(content or ""))
                if m:
                    current_price = m.group(0)

        badges: list[str] = []
        for hint in ("new", "bestseller", "sale", "clearance"):
            if html.lower().find(hint) != -1 and hint not in badges:
                if soup.find(string=re.compile(rf"\b{hint}\b", re.I)):
                    badges.append(hint)

        material_raw = None
        for label in soup.find_all(string=re.compile(r"material|fabric", re.I)):
            parent = label.parent
            if parent:
                sib = parent.find_next_sibling()
                if sib:
                    material_raw = sib.get_text(" ", strip=True)
                    break

        stock_status = None
        for text in soup.stripped_strings:
            low = text.lower()
            if any(x in low for x in ("out of stock", "sold out", "in stock", "low stock")):
                stock_status = text
                break

        return {
            "product_url": product_url,
            "sku_key": sku,
            "title": title,
            "brand": brand,
            "description": desc,
            "current_price": current_price,
            "previous_price": prev_price,
            "promo_flag": bool(prev_price) or any(b.lower() == "sale" for b in badges),
            "stock_status": stock_status,
            "material_raw": material_raw,
            "colour_raw": None,
            "category": "Dunelm",
            "subcategory": None,
            "rating": rating,
            "review_count": reviews,
            "badges": badges,
            "key_claims": [],
            "size_variants": [],
            "colour_variants": [],
            "raw_html_path": raw_path,
        }
