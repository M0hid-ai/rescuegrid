"""Routes API computeRouteMatrix: parsing, caching and fallback (HTTP mocked)."""

from dataclasses import replace

import httpx
import pytest

import app.solver.matrix as m
from app.config import get_settings
from app.solver.matrix import Place, build_matrix


@pytest.fixture
def routes_on(monkeypatch, tmp_path):
    monkeypatch.setattr(m, "get_settings", lambda: replace(get_settings(), routes_api_key="test-key"))
    monkeypatch.setattr(m, "_disk_cache_path", lambda: tmp_path / "routes.json")
    m._mem_cache.clear()
    yield
    m._mem_cache.clear()


A = Place("a", 31.10, 74.40)
B = Place("b", 31.12, 74.45)
W = Place("w", 30.98, 74.47, inside_extent=True)


def test_parses_routes_response_and_caches(monkeypatch, routes_on):
    calls = []

    def fake_post(url, json, headers, timeout):
        calls.append((url, json, headers))
        assert headers["X-Goog-Api-Key"] == "test-key"
        assert "duration" in headers["X-Goog-FieldMask"]
        assert json["routingPreference"] == "TRAFFIC_UNAWARE"
        body = [
            {"originIndex": 0, "destinationIndex": 1, "duration": "600s", "condition": "ROUTE_EXISTS"},
            {"originIndex": 1, "destinationIndex": 0, "duration": "720s", "condition": "ROUTE_EXISTS"},
            {"originIndex": 0, "destinationIndex": 0, "condition": "ROUTE_EXISTS"},
        ]
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(m.httpx, "post", fake_post)
    tm = build_matrix([A, B], {"road": 30})
    assert tm.road_source == "routes_api"
    assert tm.minutes[0][1] == 10.0 and tm.minutes[1][0] == 12.0
    # second build hits the cache, not the API
    tm2 = build_matrix([A, B], {"road": 30})
    assert len(calls) == 1 and tm2.minutes == tm.minutes


def test_boat_legs_never_call_routes(monkeypatch, routes_on):
    monkeypatch.setattr(m.httpx, "post", lambda *a, **k: pytest.fail("Routes API called for a boat leg"))
    tm = build_matrix([A, W], {"road": 30, "boat": 12})
    assert tm.modes[0][1] == "boat"


def test_falls_back_to_haversine_on_error(monkeypatch, routes_on):
    def boom(*a, **k):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(m.httpx, "post", boom)
    tm = build_matrix([A, B], {"road": 30})
    assert tm.road_source == "haversine"
    assert 8 < tm.minutes[0][1] < 15  # ~5.3 km at 30 km/h
