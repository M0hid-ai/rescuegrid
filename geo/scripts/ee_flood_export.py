"""Headless Earth Engine flood mapping for RescueGrid by InitialCommitSiri.

Same processing as geo/notebooks/flood_punjab_2025.ipynb, runnable from a terminal:

    pip install -r geo/requirements.txt
    earthengine authenticate                      # one time, opens a browser
    EE_PROJECT=<your-noncommercial-ee-project> python geo/scripts/ee_flood_export.py

Writes geo/exports/flood_extent.geojson and geo/exports/buildings_grid.geojson. The API
prefers these over the mock layers automatically (restart the API after exporting).

Method (Sentinel-1 SAR change detection, after the UN-SPIDER recommended practice):
  1. COPERNICUS/S1_GRD, IW mode, VV, one orbit direction; pick the acquisition nearest the
     flood peak, then a pre-event median composite from the SAME relative orbit.
  2. Speckle filter (focal median, 50 m), then change detection: flooded where backscatter
     dropped by more than DIFF_DB and the post-event pixel is dark (open water).
  3. Masks: JRC Global Surface Water (permanent water, seasonality >= 10 months) and slope > 5°
     (USGS/SRTMGL1_003). Remove specks with connectedPixelCount.
  4. Vectorise and simplify the flood extent.
  5. GOOGLE/Research/open-buildings/v3/polygons (confidence >= 0.70): count building
     centroids inside the flood per 500 m grid cell.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# ----------------------------------------------------------------------------- parameters
# Area of interest: Kasur district along the Sutlej (lng_min, lat_min, lng_max, lat_max).
AOI_BBOX = [float(x) for x in os.getenv("AOI_BBOX", "74.15,30.85,74.65,31.15").split(",")]
PRE_START = os.getenv("PRE_START", "2025-08-01")
PRE_END = os.getenv("PRE_END", "2025-08-15")
PEAK_DATE = os.getenv("PEAK_DATE", "2025-08-30")  # pass nearest this date is used
PEAK_WINDOW_DAYS = int(os.getenv("PEAK_WINDOW_DAYS", "8"))
ORBIT_PASS = os.getenv("ORBIT_PASS", "DESCENDING")  # or ASCENDING
DIFF_DB = float(os.getenv("DIFF_DB", "-3.0"))  # post - pre (dB) below this = change
WATER_DB = float(os.getenv("WATER_DB", "-16.0"))  # post-event VV below this = open water
SLOPE_MAX_DEG = 5
SMOOTH_M = 50
MIN_CONNECTED_PX = 8
VECTOR_SCALE_M = 40
SIMPLIFY_M = 120
CELL_M = 500
BUILDING_CONFIDENCE = 0.70

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "geo" / "exports"


def build(ee):
    """Return (aoi, flood_image, metadata) as Earth Engine objects."""
    aoi = ee.Geometry.Rectangle(AOI_BBOX)
    peak = ee.Date(PEAK_DATE)

    s1 = (
        ee.ImageCollection("COPERNICUS/S1_GRD")
        .filter(ee.Filter.eq("instrumentMode", "IW"))
        .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VV"))
        .filter(ee.Filter.eq("orbitProperties_pass", ORBIT_PASS))
        .filterBounds(aoi)
        .select("VV")
    )

    # post-event: the pass nearest the peak (within +/- PEAK_WINDOW_DAYS)
    post_col = s1.filterDate(peak.advance(-PEAK_WINDOW_DAYS, "day"), peak.advance(PEAK_WINDOW_DAYS + 1, "day"))
    post_col = post_col.map(lambda im: im.set("dt", ee.Number(im.date().difference(peak, "hour")).abs()))
    nearest = ee.Image(post_col.sort("dt").first())
    orbit = nearest.get("relativeOrbitNumber_start")
    post_date = nearest.date()
    post = s1.filterDate(post_date, post_date.advance(1, "day")).filter(ee.Filter.eq("relativeOrbitNumber_start", orbit)).mosaic().clip(aoi)

    # pre-event: median composite, same relative orbit
    pre = s1.filterDate(PRE_START, PRE_END).filter(ee.Filter.eq("relativeOrbitNumber_start", orbit)).median().clip(aoi)

    # speckle filter
    pre_f = pre.focalMedian(SMOOTH_M, "circle", "meters")
    post_f = post.focalMedian(SMOOTH_M, "circle", "meters")

    # change detection (S1_GRD is already in dB)
    diff = post_f.subtract(pre_f)
    flooded = diff.lt(DIFF_DB).And(post_f.lt(WATER_DB))

    # masks: permanent water and steep terrain
    gsw = ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("seasonality")
    permanent = gsw.gte(10).unmask(0)
    slope = ee.Terrain.slope(ee.Image("USGS/SRTMGL1_003"))
    flooded = flooded.where(permanent, 0).where(slope.gt(SLOPE_MAX_DEG), 0)
    flooded = flooded.updateMask(flooded.connectedPixelCount(25, True).gte(MIN_CONNECTED_PX)).selfMask().rename("flood")

    meta = {
        "aoi_bbox": AOI_BBOX,
        "pre": [PRE_START, PRE_END],
        "peak_target": PEAK_DATE,
        "post_image_date": post_date.format("YYYY-MM-dd"),
        "relative_orbit": orbit,
        "orbit_pass": ORBIT_PASS,
        "thresholds": {"diff_db": DIFF_DB, "water_db": WATER_DB, "slope_max_deg": SLOPE_MAX_DEG},
    }
    return aoi, flooded, meta


def flood_vectors(ee, aoi, flooded):
    vectors = flooded.reduceToVectors(
        geometry=aoi,
        scale=VECTOR_SCALE_M,
        geometryType="polygon",
        eightConnected=True,
        labelProperty="flood",
        maxPixels=1e10,
        bestEffort=True,
    )
    return vectors.map(lambda f: f.simplify(SIMPLIFY_M))


def buildings_grid(ee, aoi, flood_fc):
    flood_geom = flood_fc.geometry(maxError=SIMPLIFY_M)
    buildings = (
        ee.FeatureCollection("GOOGLE/Research/open-buildings/v3/polygons")
        .filterBounds(aoi)
        .filter(ee.Filter.gte("confidence", BUILDING_CONFIDENCE))
        .map(lambda f: ee.Feature(f.geometry().centroid(1)))
        .filterBounds(flood_geom)
    )
    grid = aoi.coveringGrid(ee.Projection("EPSG:4326").atScale(CELL_M), CELL_M).filterBounds(flood_geom)
    counted = grid.map(lambda cell: cell.set({"buildings": buildings.filterBounds(cell.geometry()).size(), "cell_m": CELL_M}))
    return counted.filter(ee.Filter.gt("buildings", 0))


def main() -> int:
    try:
        import ee
    except ImportError:
        print("earthengine-api not installed: pip install -r geo/requirements.txt", file=sys.stderr)
        return 2
    project = os.getenv("EE_PROJECT")
    try:
        ee.Initialize(project=project) if project else ee.Initialize()
    except Exception as exc:
        print(f"Earth Engine init failed ({type(exc).__name__}). Run `earthengine authenticate` and set EE_PROJECT.", file=sys.stderr)
        return 3

    aoi, flooded, meta = build(ee)
    meta_info = ee.Dictionary(meta).getInfo()
    print("post-event image:", meta_info["post_image_date"], "orbit", meta_info["relative_orbit"])

    vectors = flood_vectors(ee, aoi, flooded)
    extent = vectors.getInfo()
    grid = buildings_grid(ee, aoi, vectors).getInfo()

    stamp = datetime.now(timezone.utc).isoformat()
    props = {
        "source": "Sentinel-1 GRD change detection (Earth Engine) + Google Open Buildings v3",
        "event": "Punjab river floods, Aug–Sep 2025",
        "generated_at": stamp,
        "generator": "geo/scripts/ee_flood_export.py",
        **meta_info,
    }
    extent["properties"] = props
    for f in extent.get("features", []):
        f["properties"] = {"class": "flood"}
    grid["properties"] = props
    for f in grid.get("features", []):
        f["properties"] = {"buildings": int(f["properties"].get("buildings", 0)), "cell_m": CELL_M}

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "flood_extent.geojson").write_text(json.dumps(extent), encoding="utf-8")
    (OUT_DIR / "buildings_grid.geojson").write_text(json.dumps(grid), encoding="utf-8")
    total = sum(f["properties"]["buildings"] for f in grid.get("features", []))
    print(f"wrote {len(extent.get('features', []))} flood polygons, {len(grid.get('features', []))} cells, {total} buildings → geo/exports/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
