from __future__ import annotations

import logging
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from sku_intel.crawler.common.http import build_client, fetch_text
from sku_intel.crawler.sites.dunelm import config as dunelm_config

logger = logging.getLogger(__name__)

_PRODUCT_PATH = re.compile(r"/product/[^?#]+", re.I)


class DunelmDiscovery:
    def __init__(
        self,
        category_urls: list[str] | None = None,
        max_pages_per_category: int | None = None,
        max_products: int | None = None,
    ) -> None:
        self._category_urls = category_urls or dunelm_config.DEFAULT_CATEGORY_URLS
        self._max_pages = max_pages_per_category or dunelm_config.DEFAULT_MAX_PAGES_PER_CATEGORY
        self._max_products = max_products or dunelm_config.DEFAULT_MAX_PRODUCTS

    def discover_product_urls(self) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        with build_client() as client:
            for cat in self._category_urls:
                for page in range(1, self._max_pages + 1):
                    url = cat if page == 1 else f"{cat.rstrip('/')}?page={page}"
                    try:
                        html, _ = fetch_text(client, url)
                    except Exception as e:
                        logger.warning("Listing fetch failed %s: %s", url, e)
                        break
                    found = self._parse_listing(html, base=url)
                    if not found and page > 1:
                        break
                    for u in found:
                        if u not in seen:
                            seen.add(u)
                            out.append(u)
                            if len(out) >= self._max_products:
                                return out
        return out

    def _parse_listing(self, html: str, base: str) -> list[str]:
        soup = BeautifulSoup(html, "lxml")
        base_host = urlparse(base).netloc.lower()
        urls: list[str] = []
        for a in soup.select('a[href*="product"]'):
            href = a.get("href")
            if not href or not isinstance(href, str):
                continue
            if "/product/" not in href.lower():
                continue
            full = urljoin(base, href)
            if urlparse(full).netloc.lower() != base_host:
                continue
            path = urlparse(full).path
            if _PRODUCT_PATH.search(path):
                urls.append(full.split("?")[0].split("#")[0])
        return list(dict.fromkeys(urls))
