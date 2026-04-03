from datetime import date

from sku_intel.normalization.pipeline import normalize_raw_product


def test_normalize_raw_minimal():
    raw = {
        "product_url": "https://example.com/p/1",
        "stock_status": "Sold out",
        "material_raw": "100% washed cotton",
    }
    s = normalize_raw_product(raw, company_slug="testco", crawl_date=date(2026, 4, 1))
    assert s.stock_status == "out_of_stock"
    assert s.material_normalized is not None
    assert "cotton" in s.material_normalized["fibres"]
