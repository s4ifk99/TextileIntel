from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable

if TYPE_CHECKING:
    from sku_intel.crawler.common.discovery_base import DiscoveryProtocol
    from sku_intel.crawler.common.extract_base import ExtractProtocol


@dataclass(frozen=True)
class SiteAdapter:
    slug: str
    make_discovery: Callable[[dict[str, Any] | None], "DiscoveryProtocol"]
    make_extract: Callable[[dict[str, Any] | None], "ExtractProtocol"]


_REGISTRY: dict[str, SiteAdapter] = {}


def register(adapter: SiteAdapter) -> None:
    _REGISTRY[adapter.slug] = adapter


def get_adapter(slug: str) -> SiteAdapter | None:
    return _REGISTRY.get(slug)
