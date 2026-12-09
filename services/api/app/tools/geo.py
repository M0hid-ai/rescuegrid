"""Satellite-layer verification: point-in-polygon on the hazard extent + building counts.

RescueGrid by InitialCommitSiri. Prefers real Earth Engine exports over mock layers.
Hazard-agnostic: the layer paths come from the hazard config's satellite_layer.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from shapely.geometry import Point, shape
from shapely.prepared import prep
from shapely.strtree import STRtree

from app.config import get_settings
from app.hazards.loader import get_hazard

EARTH_RADIUS_KM = 6371.0088
NEARBY_RADIUS_M = 750.0


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def _resolve(rel: str | None) -> Path | None:
    if not rel:
        return None
    p = Path(rel)
    return p if p.is_absolute() else get_settings().root / p


def _pick(real: str | None, mock: str | None) -> tuple[Path | None, str]:
    rp, mp = _resolve(real), _resolve(mock)
    if rp and rp.is_file():
        return rp, "real"
    if mp and mp.is_file():
        return mp, "mock"
    return None, "none"


@dataclass
class HazardLayer:
    hazard_id: str
    layer: str  # real | mock | none
    extent_path: Path | None
    buildings_path: Path | None
    extent_geojson: dict | None
    buildings_geojson: dict | None

    def __post_init__(self) -> None:
        self._extent_polys = []
        if self.extent_geojson:
            for f in self.extent_geojson.get("features", []):
                self._extent_polys.append(shape(f["geometry"]))
        self._extent_tree = STRtree(self._extent_polys) if self._extent_polys else None
        self._prepared = [prep(g) for g in self._extent_polys]

        self._cells = []
        self._cell_counts: list[int] = []
        if self.buildings_geojson:
            for f in self.buildings_geojson.get("features", []):
                self._cells.append(shape(f["geometry"]))
                self._cell_counts.append(int(f.get("properties", {}).get("buildings", 0)))
        self._cell_tree = STRtree(self._cells) if self._cells else None

    def inside_extent(self, lat: float, lng: float) -> bool:
        if self._extent_tree is None:
            return False
        pt = Point(lng, lat)
        for idx in self._extent_tree.query(pt):
            if self._prepared[int(idx)].contains(pt):
                return True
        return False

    def buildings_near(self, lat: float, lng: float, radius_m: float = NEARBY_RADIUS_M) -> int:
        """Sum building counts of grid cells whose centroid is within radius_m."""
        if self._cell_tree is None:
            return 0
        deg = radius_m / 111_320.0
        pt = Point(lng, lat)
        total = 0
        for idx in self._cell_tree.query(pt.buffer(deg * 1.5)):
            c = self._cells[int(idx)].centroid
            if haversine_km(lat, lng, c.y, c.x) * 1000 <= radius_m:
                total += self._cell_counts[int(idx)]
        return total


@lru_cache(maxsize=8)
def get_layer(hazard_id: str) -> HazardLayer:
    cfg = get_hazard(hazard_id)
    sl = cfg.satellite_layer
    if sl is None:
        return HazardLayer(hazard_id, "none", None, None, None, None)
    ep, elayer = _pick(sl.extent_geojson, sl.extent_mock_geojson)
    bp, blayer = _pick(sl.buildings_geojson, sl.buildings_mock_geojson)
    layer = elayer if elayer == blayer else f"{elayer}+{blayer}"
    ej = json.loads(ep.read_text(encoding="utf-8")) if ep else None
    bj = json.loads(bp.read_text(encoding="utf-8")) if bp else None
    return HazardLayer(hazard_id, layer, ep, bp, ej, bj)


def verify_location(lat: float, lng: float, hazard: str) -> dict:
    """Tool: is this point inside the satellite hazard extent, and how many buildings are near it?"""
    layer = get_layer(hazard)
    return {
        "satellite_confirmed": layer.inside_extent(lat, lng),
        "buildings_nearby": layer.buildings_near(lat, lng),
        "layer": layer.layer,
    }
