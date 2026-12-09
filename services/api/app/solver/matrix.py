"""Travel-time matrix. RescueGrid by InitialCommitSiri.

- Road legs: Google Routes API computeRouteMatrix (TRAFFIC_UNAWARE, cached in memory + on disk).
- If either endpoint is inside the hazard extent and the hazard defines a boat speed:
  boat time = haversine / boat_kmh.
- If the Routes API is unavailable or fails: haversine / road_kmh.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
from dataclasses import dataclass
from pathlib import Path

import httpx

from app.config import get_settings
from app.tools.geo import haversine_km

log = logging.getLogger(__name__)

ROUTES_URL = "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix"
FIELD_MASK = "originIndex,destinationIndex,duration,distanceMeters,status,condition"
MAX_ELEMENTS = 625  # Routes API limit for TRAFFIC_UNAWARE

_lock = threading.Lock()
_mem_cache: dict[str, float] = {}


@dataclass(frozen=True)
class Place:
    key: str
    lat: float
    lng: float
    inside_extent: bool = False


@dataclass
class TravelMatrix:
    places: list[Place]
    minutes: list[list[float]]
    modes: list[list[str]]  # road | boat
    road_source: str  # routes_api | haversine | mixed

    def as_dict(self) -> dict:
        return {
            "keys": [p.key for p in self.places],
            "minutes": self.minutes,
            "modes": self.modes,
            "road_source": self.road_source,
        }


def _pair_key(a: Place, b: Place) -> str:
    return f"{a.lat:.5f},{a.lng:.5f}>{b.lat:.5f},{b.lng:.5f}"


def _disk_cache_path() -> Path:
    p = get_settings().root / "services" / "api" / ".cache" / "routes_matrix.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _load_disk_cache() -> None:
    p = _disk_cache_path()
    if p.is_file() and not _mem_cache:
        try:
            _mem_cache.update(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass


def _save_disk_cache() -> None:
    try:
        _disk_cache_path().write_text(json.dumps(_mem_cache), encoding="utf-8")
    except OSError:
        pass


def _waypoint(p: Place) -> dict:
    return {"waypoint": {"location": {"latLng": {"latitude": p.lat, "longitude": p.lng}}}}


def _parse_duration(s: str | None) -> float | None:
    if not s or not s.endswith("s"):
        return None
    try:
        return float(s[:-1]) / 60.0
    except ValueError:
        return None


def fetch_routes_matrix(origins: list[Place], dests: list[Place], api_key: str, timeout: float = 8.0) -> dict[tuple[int, int], float]:
    """Call computeRouteMatrix. Returns {(i, j): minutes} for elements that succeeded."""
    body = {
        "origins": [_waypoint(p) for p in origins],
        "destinations": [_waypoint(p) for p in dests],
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_UNAWARE",
    }
    headers = {"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": FIELD_MASK, "Content-Type": "application/json"}
    resp = httpx.post(ROUTES_URL, json=body, headers=headers, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()
    out: dict[tuple[int, int], float] = {}
    for el in data if isinstance(data, list) else []:
        if el.get("condition") not in (None, "ROUTE_EXISTS"):
            continue
        mins = _parse_duration(el.get("duration"))
        if mins is not None:
            out[(int(el.get("originIndex", 0)), int(el.get("destinationIndex", 0)))] = mins
    return out


def build_matrix(places: list[Place], speeds_kmh: dict[str, float] | None = None, use_routes_api: bool = True) -> TravelMatrix:
    speeds = {"road": 30.0, "boat": 12.0, **(speeds_kmh or {})}
    road_kmh = float(speeds.get("road", 30.0))
    boat_kmh = speeds.get("boat")
    n = len(places)
    minutes = [[0.0] * n for _ in range(n)]
    modes = [["road"] * n for _ in range(n)]

    settings = get_settings()
    road_pairs: list[tuple[int, int]] = []
    for i, a in enumerate(places):
        for j, b in enumerate(places):
            if i == j:
                continue
            if boat_kmh and (a.inside_extent or b.inside_extent):
                minutes[i][j] = haversine_km(a.lat, a.lng, b.lat, b.lng) / float(boat_kmh) * 60.0
                modes[i][j] = "boat"
            else:
                road_pairs.append((i, j))

    sources: set[str] = set()
    with _lock:
        _load_disk_cache()
        missing = [(i, j) for i, j in road_pairs if _pair_key(places[i], places[j]) not in _mem_cache]
        if missing and use_routes_api and settings.routes_api_key and n * n <= MAX_ELEMENTS:
            try:
                origin_idx = sorted({i for i, _ in missing})
                dest_idx = sorted({j for _, j in missing})
                got = fetch_routes_matrix([places[i] for i in origin_idx], [places[j] for j in dest_idx], settings.routes_api_key)
                for (oi, di), mins in got.items():
                    a, b = places[origin_idx[oi]], places[dest_idx[di]]
                    _mem_cache[_pair_key(a, b)] = round(mins, 2)
                _save_disk_cache()
            except Exception as exc:  # network, auth, quota: fall back silently
                log.warning("Routes API matrix failed, using haversine fallback: %s", type(exc).__name__)

        for i, j in road_pairs:
            k = _pair_key(places[i], places[j])
            if k in _mem_cache:
                minutes[i][j] = _mem_cache[k]
                sources.add("routes_api")
            else:
                a, b = places[i], places[j]
                minutes[i][j] = haversine_km(a.lat, a.lng, b.lat, b.lng) / road_kmh * 60.0
                sources.add("haversine")

    road_source = sources.pop() if len(sources) == 1 else ("mixed" if sources else "none")
    minutes = [[round(v, 2) for v in row] for row in minutes]
    return TravelMatrix(places, minutes, modes, road_source)


def matrix_fingerprint(places: list[Place]) -> str:
    raw = "|".join(f"{p.key}:{p.lat:.5f},{p.lng:.5f}:{int(p.inside_extent)}" for p in places)
    return hashlib.sha1(raw.encode()).hexdigest()[:10]
