from __future__ import annotations

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class ExtractProtocol(Protocol):
    """Product detail page → raw fields (site-specific strings)."""

    def extract_product(self, product_url: str) -> dict[str, Any]:
        ...
