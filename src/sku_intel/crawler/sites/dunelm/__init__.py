from typing import Any

from sku_intel.crawler.sites.dunelm.discovery import DunelmDiscovery
from sku_intel.crawler.sites.dunelm.extract import DunelmExtract
from sku_intel.crawler.sites.registry import SiteAdapter, register


def _discovery(cfg: dict[str, Any] | None) -> DunelmDiscovery:
    c = cfg or {}
    return DunelmDiscovery(
        category_urls=c.get("category_urls"),
        max_pages_per_category=c.get("max_pages_per_category"),
        max_products=c.get("max_products"),
    )


def _extract(cfg: dict[str, Any] | None) -> DunelmExtract:
    _ = cfg
    return DunelmExtract()


register(
    SiteAdapter(
        slug="dunelm",
        make_discovery=_discovery,
        make_extract=_extract,
    )
)
