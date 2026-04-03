from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class DiscoveryProtocol(Protocol):
    """Listing/category crawl: yield absolute product URLs."""

    def discover_product_urls(self) -> list[str]:
        ...
