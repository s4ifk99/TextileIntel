from sku_intel.ui.talking_points import talking_points_from_overview


def test_empty_snapshots():
    lines = talking_points_from_overview({"snapshot_count": 0})
    assert any("No snapshot rows" in x for x in lines)


def test_basic_stats():
    lines = talking_points_from_overview(
        {
            "snapshot_count": 100,
            "median_price": "19.99",
            "with_price_count": 80,
            "promo_pct": 12.5,
            "promo_count": 12,
            "stock_counts": {"in_stock": 70, "out_of_stock": 30},
        }
    )
    text = " ".join(lines)
    assert "100" in text
    assert "19.99" in text
    assert "12.5%" in text or "12.5" in text
    assert "in_stock" in text
