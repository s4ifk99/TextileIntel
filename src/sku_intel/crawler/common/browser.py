"""Playwright helper — optional; install with pip install -e '.[browser]' and playwright install."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any


@contextmanager
def sync_playwright_page(**launch_kwargs: Any) -> Iterator[Any]:
    """Yield a Playwright page; no-op if playwright not installed."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise RuntimeError(
            "Playwright not installed. Use: pip install -e '.[browser]' && playwright install chromium"
        ) from e

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, **launch_kwargs)
        page = browser.new_page()
        try:
            yield page
        finally:
            browser.close()


def fetch_html_with_browser(url: str) -> str:
    with sync_playwright_page() as page:
        page.goto(url, wait_until="domcontentloaded")
        return page.content()
