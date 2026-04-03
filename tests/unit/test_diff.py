from decimal import Decimal
from types import SimpleNamespace

from sku_intel.intelligence.diff import diff_snapshot_rows
from sku_intel.intelligence.event_types import EventType


def test_sku_added_and_removed():
    prev = [SimpleNamespace(id=1, identity_key="a", sku_key=None, product_url="u1", current_price=Decimal("10"), previous_price=None, promo_flag=False, stock_status="in_stock")]
    curr = [SimpleNamespace(id=2, identity_key="b", sku_key=None, product_url="u2", current_price=Decimal("5"), previous_price=None, promo_flag=False, stock_status="in_stock")]
    ev = diff_snapshot_rows(prev, curr)
    types = {e.event_type for e in ev}
    assert EventType.sku_removed in types
    assert EventType.sku_added in types


def test_price_drop():
    prev = [SimpleNamespace(id=1, identity_key="x", sku_key="S", product_url="u", current_price=Decimal("20"), previous_price=None, promo_flag=False, stock_status="in_stock")]
    curr = [SimpleNamespace(id=2, identity_key="x", sku_key="S", product_url="u", current_price=Decimal("15"), previous_price=None, promo_flag=False, stock_status="in_stock")]
    ev = diff_snapshot_rows(prev, curr)
    assert any(e.event_type == EventType.price_drop for e in ev)


def test_stockout_started():
    prev = [SimpleNamespace(id=1, identity_key="x", sku_key=None, product_url="u", current_price=None, previous_price=None, promo_flag=False, stock_status="in_stock")]
    curr = [SimpleNamespace(id=2, identity_key="x", sku_key=None, product_url="u", current_price=None, previous_price=None, promo_flag=False, stock_status="out_of_stock")]
    ev = diff_snapshot_rows(prev, curr)
    assert any(e.event_type == EventType.stockout_started for e in ev)
