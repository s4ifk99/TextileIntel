from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class EventType(StrEnum):
    sku_added = "sku_added"
    sku_removed = "sku_removed"
    price_drop = "price_drop"
    price_increase = "price_increase"
    discount_started = "discount_started"
    discount_deepened = "discount_deepened"
    stockout_started = "stockout_started"
    restocked = "restocked"


class EventDraft(BaseModel):
    event_type: EventType
    identity_key: str
    sku_key: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    from_snapshot_id: int | None = None
    to_snapshot_id: int | None = None
