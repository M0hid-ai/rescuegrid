"""Generate hand-drawn MOCK flood layers for the Kasur / Sutlej demo AOI.

RescueGrid by InitialCommitSiri.

These are NOT satellite products. They approximate the shape of a riverine flood
band along the Sutlej south-east of Kasur (Punjab, Pakistan) so the pipeline can
run before the Earth Engine exports (geo/notebooks/flood_punjab_2025.ipynb) exist.
Output is deterministic.

Usage:  python geo/scripts/make_mock_geo.py
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from shapely.geometry import LineString, Point, box, mapping
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "geo" / "exports" / "mock"

# Approximate Sutlej course (lng, lat), NE -> SW: along the border to Hussainiwala, then
# south-west into Kasur district. Traced from the OpenStreetMap basemap (river, not border).
SUTLEJ = [
    (74.643, 31.070),
    (74.601, 31.050),
    (74.567, 31.008),
    (74.560, 30.984),
    (74.504, 30.967),
    (74.441, 30.940),
    (74.392, 30.912),
    (74.343, 30.885),
    (74.300, 30.850),
]

# Extra flooded lobes over low-lying villages on the Pakistani bank (lng, lat, radius_deg).
LOBES = [
    (74.585, 31.040, 0.014),
    (74.520, 30.985, 0.020),
    (74.455, 30.958, 0.020),
    (74.385, 30.925, 0.018),
]

# Village "seeds" that make the building grid look plausible (lng, lat, weight).
VILLAGES = [
    (74.446, 31.116, 1.0),  # Kasur city (outside extent)
    (74.585, 31.040, 0.5),
    (74.522, 30.988, 0.8),
    (74.457, 30.960, 0.8),
    (74.420, 30.940, 0.5),
    (74.386, 30.926, 0.7),
    (74.330, 30.880, 0.4),
]

CELL_M = 500.0


def flood_extent():
    band = LineString(SUTLEJ).buffer(0.022, cap_style="round")
    lobes = [Point(x, y).buffer(r) for x, y, r in LOBES]
    geom = unary_union([band, *lobes]).simplify(0.002, preserve_topology=True)
    return geom


def building_grid(extent):
    lat0 = 31.0
    dlat = CELL_M / 111_320.0
    dlng = CELL_M / (111_320.0 * math.cos(math.radians(lat0)))
    minx, miny, maxx, maxy = extent.bounds
    features = []
    y = miny
    row = 0
    while y < maxy:
        x = minx
        col = 0
        while x < maxx:
            cell = box(x, y, x + dlng, y + dlat)
            if cell.intersects(extent):
                cx, cy = x + dlng / 2, y + dlat / 2
                density = 0.0
                for vx, vy, w in VILLAGES:
                    d = math.hypot((cx - vx) * 95, (cy - vy) * 111)  # km
                    density += w * math.exp(-((d / 1.6) ** 2))
                # deterministic jitter so the grid isn't perfectly smooth
                jitter = ((row * 7919 + col * 104729) % 17) / 17.0
                count = int(round(90 * density + 4 * jitter))
                if count > 0:
                    features.append(
                        {
                            "type": "Feature",
                            "properties": {"buildings": count, "cell_m": CELL_M},
                            "geometry": mapping(cell),
                        }
                    )
            x += dlng
            col += 1
        y += dlat
        row += 1
    return features


def rounded(obj, nd=5):
    if isinstance(obj, float):
        return round(obj, nd)
    if isinstance(obj, (list, tuple)):
        return [rounded(o, nd) for o in obj]
    if isinstance(obj, dict):
        return {k: rounded(v, nd) for k, v in obj.items()}
    return obj


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    extent = flood_extent()
    meta = {
        "source": "MOCK — hand-drawn approximation, not satellite data",
        "aoi": "Kasur district, Sutlej river, Punjab, Pakistan",
        "event": "Punjab river floods, late Aug–Sep 2025 (demo scenario)",
        "generator": "geo/scripts/make_mock_geo.py",
    }
    fc_extent = {
        "type": "FeatureCollection",
        "properties": meta,
        "features": [
            {"type": "Feature", "properties": {"class": "flood", **meta}, "geometry": rounded(mapping(extent))}
        ],
    }
    cells = building_grid(extent)
    fc_b = {"type": "FeatureCollection", "properties": meta, "features": rounded(cells)}
    (OUT / "flood_extent.mock.geojson").write_text(json.dumps(fc_extent), encoding="utf-8")
    (OUT / "buildings_grid.mock.geojson").write_text(json.dumps(fc_b), encoding="utf-8")
    total = sum(f["properties"]["buildings"] for f in cells)
    print(f"extent area ~{extent.area * 111 * 95:.0f} km2, {len(cells)} cells, {total} buildings")


if __name__ == "__main__":
    main()
