from sku_intel.crawler.common.identity import canonical_product_url, compute_identity_key


def test_canonical_url_strips_trailing_slash():
    assert canonical_product_url("https://WWW.Example.com/path/") == "https://www.example.com/path"


def test_identity_prefers_sku():
    assert compute_identity_key("https://x.com/p/1", "SKU123") == "SKU123"


def test_identity_hash_without_sku():
    k = compute_identity_key("https://x.com/p/1", None)
    assert len(k) == 64
