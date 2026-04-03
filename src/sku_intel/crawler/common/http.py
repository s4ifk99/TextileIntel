from __future__ import annotations

import time
from typing import Any

import httpx

from sku_intel.config import get_settings


def build_client(**kwargs: Any) -> httpx.Client:
    settings = get_settings()
    headers = {"User-Agent": settings.user_agent, "Accept-Language": "en-GB,en;q=0.9"}
    return httpx.Client(
        headers=headers,
        timeout=settings.http_timeout_s,
        follow_redirects=True,
        **kwargs,
    )


def polite_get(client: httpx.Client, url: str) -> httpx.Response:
    settings = get_settings()
    if settings.http_delay_s > 0:
        time.sleep(settings.http_delay_s)
    return client.get(url)


def fetch_text(client: httpx.Client, url: str) -> tuple[str, int]:
    r = polite_get(client, url)
    r.raise_for_status()
    return r.text, r.status_code
