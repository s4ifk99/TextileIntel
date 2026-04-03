import pytest

from sku_intel.normalization.stock import StockState, normalize_stock


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Sold out", StockState.out_of_stock),
        ("Currently unavailable", StockState.out_of_stock),
        ("Out of stock online", StockState.out_of_stock),
        ("In stock", StockState.in_stock),
        ("Add to basket", StockState.in_stock),
        ("Low stock", StockState.low_stock),
        ("Pre-order now", StockState.pre_order),
        ("", StockState.unknown),
        (None, StockState.unknown),
    ],
)
def test_normalize_stock(text, expected):
    assert normalize_stock(text) == expected
