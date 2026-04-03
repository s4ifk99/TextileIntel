"""Compare two snapshot sets keyed by identity_key.

identity_key is computed in crawler.common.identity: prefer retailer sku_key, else hash of canonical URL.
This keeps one logical SKU stable for diffing when the site does not expose a SKU.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sku_intel.intelligence.event_types import EventDraft, EventType
from sku_intel.normalization.stock import StockState


def _stock(s: str | None) -> StockState:
    if not s:
        return StockState.unknown
    try:
        return StockState(s)
    except ValueError:
        return StockState.unknown


@dataclass(frozen=True)
class _Row:
    id: int
    identity_key: str
    sku_key: str | None
    product_url: str
    current_price: Decimal | None
    previous_price: Decimal | None
    promo_flag: bool
    stock_status: str | None


def _row_from_orm(obj: Any) -> _Row:
    return _Row(
        id=int(obj.id),
        identity_key=str(obj.identity_key),
        sku_key=obj.sku_key,
        product_url=str(obj.product_url),
        current_price=obj.current_price,
        previous_price=obj.previous_price,
        promo_flag=bool(obj.promo_flag),
        stock_status=obj.stock_status,
    )


def diff_snapshot_rows(prev: list[Any], curr: list[Any]) -> list[EventDraft]:
    """prev/curr: ORM ProductSnapshot rows or any object with the same attributes."""
    pm = {_row_from_orm(x).identity_key: _row_from_orm(x) for x in prev}
    cm = {_row_from_orm(x).identity_key: _row_from_orm(x) for x in curr}
    events: list[EventDraft] = []

    for ik, c in cm.items():
        p = pm.get(ik)
        if p is None:
            events.append(
                EventDraft(
                    event_type=EventType.sku_added,
                    identity_key=ik,
                    sku_key=c.sku_key,
                    payload={"product_url": c.product_url},
                    to_snapshot_id=c.id,
                )
            )
            continue

        if p.current_price is not None and c.current_price is not None and c.current_price < p.current_price:
            events.append(
                EventDraft(
                    event_type=EventType.price_drop,
                    identity_key=ik,
                    sku_key=c.sku_key,
                    payload={
                        "from_price": str(p.current_price),
                        "to_price": str(c.current_price),
                        "product_url": c.product_url,
                    },
                    from_snapshot_id=p.id,
                    to_snapshot_id=c.id,
                )
            )
        if p.current_price is not None and c.current_price is not None and c.current_price > p.current_price:
            events.append(
                EventDraft(
                    event_type=EventType.price_increase,
                    identity_key=ik,
                    sku_key=c.sku_key,
                    payload={
                        "from_price": str(p.current_price),
                        "to_price": str(c.current_price),
                        "product_url": c.product_url,
                    },
                    from_snapshot_id=p.id,
                    to_snapshot_id=c.id,
                )
            )

        if not p.promo_flag and c.promo_flag:
            events.append(
                EventDraft(
                    event_type=EventType.discount_started,
                    identity_key=ik,
                    sku_key=c.sku_key,
                    payload={"product_url": c.product_url},
                    from_snapshot_id=p.id,
                    to_snapshot_id=c.id,
                )
            )
        if (
            p.promo_flag
            and c.promo_flag
            and p.current_price is not None
            and c.current_price is not None
            and c.current_price < p.current_price
        ):
            events.append(
                EventDraft(
                    event_type=EventType.discount_deepened,
                    identity_key=ik,
                    sku_key=c.sku_key,
                    payload={
                        "from_price": str(p.current_price),
                        "to_price": str(c.current_price),
                        "product_url": c.product_url,
                    },
                    from_snapshot_id=p.id,
                    to_snapshot_id=c.id,
                )
            )

        p_stock = _stock(p.stock_status)
        c_stock = _stock(c.stock_status)
        if p_stock != StockState.out_of_stock and c_stock == StockState.out_of_stock:
            events.append(
                EventDraft(
                    event_type=EventType.stockout_started,
                    identity_key=ik,
                    sku_key=c.sku_key,
                    payload={"product_url": c.product_url},
                    from_snapshot_id=p.id,
                    to_snapshot_id=c.id,
                )
            )
        if p_stock == StockState.out_of_stock and c_stock != StockState.out_of_stock:
            events.append(
                EventDraft(
                    event_type=EventType.restocked,
                    identity_key=ik,
                    sku_key=c.sku_key,
                    payload={"product_url": c.product_url},
                    from_snapshot_id=p.id,
                    to_snapshot_id=c.id,
                )
            )

    for ik, p in pm.items():
        if ik not in cm:
            events.append(
                EventDraft(
                    event_type=EventType.sku_removed,
                    identity_key=ik,
                    sku_key=p.sku_key,
                    payload={"product_url": p.product_url},
                    from_snapshot_id=p.id,
                )
            )

    return events
