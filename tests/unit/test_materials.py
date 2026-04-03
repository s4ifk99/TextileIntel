from sku_intel.normalization.materials import normalize_material


def test_washed_cotton_maps_cotton():
    m = normalize_material("Garment washed 100% cotton")
    assert m is not None
    assert "cotton" in m["fibres"]


def test_polycotton():
    m = normalize_material("Poly-cotton blend")
    assert m is not None
    assert "polycotton" in m["fibres"]
