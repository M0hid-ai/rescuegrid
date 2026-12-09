from app.tools.geo import get_layer, haversine_km, verify_location


def test_inside_flood_extent():
    r = verify_location(30.962, 74.458, "flood")
    assert r["satellite_confirmed"] is True
    assert r["buildings_nearby"] > 0
    assert r["layer"] in {"mock", "real"}


def test_outside_flood_extent():
    r = verify_location(31.118, 74.452, "flood")  # Kasur city
    assert r["satellite_confirmed"] is False


def test_far_away_point_has_no_buildings():
    r = verify_location(24.86, 67.01, "flood")  # Karachi
    assert r == {"satellite_confirmed": False, "buildings_nearby": 0, "layer": r["layer"]}


def test_layer_without_satellite_config():
    layer = get_layer("road_crash")
    assert layer.layer == "none"
    assert layer.inside_extent(31.0, 74.4) is False


def test_haversine_known_distance():
    # Lahore -> Kasur is roughly 50 km
    d = haversine_km(31.5204, 74.3587, 31.1187, 74.4507)
    assert 40 < d < 50


def test_loader_prefers_real_export_over_mock(tmp_path):
    from app.tools.geo import _pick

    mock = tmp_path / "mock.geojson"
    real = tmp_path / "real.geojson"
    mock.write_text("{}", encoding="utf-8")
    assert _pick(str(real), str(mock)) == (mock, "mock")
    real.write_text("{}", encoding="utf-8")
    assert _pick(str(real), str(mock)) == (real, "real")
    assert _pick(None, None) == (None, "none")
