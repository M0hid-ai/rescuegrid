"""Regenerate geo/notebooks/flood_punjab_2025.ipynb from geo/scripts/ee_flood_export.py.

RescueGrid by InitialCommitSiri. Keeps the Colab notebook and the headless script identical.
Usage: python geo/scripts/build_notebook.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "geo" / "scripts" / "ee_flood_export.py"
OUT = ROOT / "geo" / "notebooks" / "flood_punjab_2025.ipynb"


def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip("\n").splitlines(keepends=True)}


def code(text: str) -> dict:
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": text.strip("\n").splitlines(keepends=True)}


def main() -> None:
    src = SRC.read_text(encoding="utf-8")
    params = src[src.index("# ----------------------------------------------------------------------------- parameters") : src.index("ROOT = Path")]
    params = re.sub(r'(\w+) = (float|int)\(os.getenv\("\w+", "([^"]+)"\)\)', r"\1 = \2(\3)", params)
    params = re.sub(r'AOI_BBOX = \[float\(x\) for x in os.getenv\("AOI_BBOX", "([^"]+)"\).split\(","\)\]', r"AOI_BBOX = [\1]", params)
    params = re.sub(r'(\w+) = os.getenv\("\w+", ("[^"]+")\)', r"\1 = \2", params)
    funcs = src[src.index("def build(ee):") : src.index("def main()")]

    cells = [
        md(
            """
# RescueGrid by InitialCommitSiri: Punjab flood map (Sentinel-1 + Open Buildings)

Builds the two layers RescueGrid uses for satellite verification:

* **flood_extent.geojson**: flooded area from Sentinel-1 radar change detection (works through clouds).
* **buildings_grid.geojson**: Google Open Buildings counted per 500 m cell inside the flood.

**How to run (no coding needed):** change the area/dates in the next cell if needed, then **Runtime → Run all**.
Sign in to Earth Engine when asked. At the end, download the two files from the Files panel and send them to Mohid.

Generated from `geo/scripts/ee_flood_export.py` by `geo/scripts/build_notebook.py`.
"""
        ),
        code("!pip -q install earthengine-api==1.7.56 geemap==0.39.0"),
        md("## 1. Parameters: area of interest and dates"),
        code("EE_PROJECT = 'your-earth-engine-project'  # ask Mohid\n\n" + params.strip()),
        md("## 2. Sign in to Earth Engine"),
        code(
            """
import ee, json
try:
    ee.Initialize(project=EE_PROJECT)
except Exception:
    ee.Authenticate()
    ee.Initialize(project=EE_PROJECT)
print('Earth Engine ready')
"""
        ),
        md("## 3. Processing functions (same as the headless script)"),
        code(funcs.strip()),
        md("## 4. Run the flood detection and look at the map\nBlue = detected flood. Orange = buildings inside the flood. Check it follows the rivers and flooded fields from the news."),
        code(
            """
import geemap
aoi, flooded, meta = build(ee)
meta_info = ee.Dictionary(meta).getInfo()
print('Post-event image date:', meta_info['post_image_date'], '| relative orbit', meta_info['relative_orbit'])

vectors = flood_vectors(ee, aoi, flooded)
grid = buildings_grid(ee, aoi, vectors)

m = geemap.Map(center=[(AOI_BBOX[1] + AOI_BBOX[3]) / 2, (AOI_BBOX[0] + AOI_BBOX[2]) / 2], zoom=11)
m.add_basemap('SATELLITE')
m.addLayer(flooded, {'palette': ['1c64f2']}, 'Flood (Sentinel-1)')
m.addLayer(grid.style(color='d9480f', fillColor='d9480f55', width=0.5), {}, 'Buildings grid')
m.addLayer(ee.Geometry.Rectangle(AOI_BBOX), {'color': 'white'}, 'AOI', False)
m
"""
        ),
        md("## 5. Export the two GeoJSON files"),
        code(
            """
extent = vectors.getInfo()
cells = grid.getInfo()
props = {'source': 'Sentinel-1 GRD change detection (Earth Engine) + Google Open Buildings v3',
         'event': 'Punjab river floods, Aug-Sep 2025', 'generator': 'geo/notebooks/flood_punjab_2025.ipynb', **meta_info}
extent['properties'] = props
for f in extent['features']:
    f['properties'] = {'class': 'flood'}
cells['properties'] = props
for f in cells['features']:
    f['properties'] = {'buildings': int(f['properties'].get('buildings', 0)), 'cell_m': CELL_M}
with open('flood_extent.geojson', 'w') as fh:
    json.dump(extent, fh)
with open('buildings_grid.geojson', 'w') as fh:
    json.dump(cells, fh)
print(len(extent['features']), 'flood polygons;', len(cells['features']), 'cells;',
      sum(f['properties']['buildings'] for f in cells['features']), 'buildings in the flood')
print('Download flood_extent.geojson and buildings_grid.geojson from the Files panel (left).')
"""
        ),
    ]
    nb = {
        "cells": cells,
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}, "language_info": {"name": "python"}, "colab": {"provenance": []}},
        "nbformat": 4,
        "nbformat_minor": 5,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(nb, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
