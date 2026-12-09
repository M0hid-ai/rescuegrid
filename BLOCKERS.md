# Blockers — RescueGrid by InitialCommitSiri

Things that could not be done unattended, and the exact fix. Everything below runs on mocks until fixed.

## 1. Gemini API key rejected (401)
- **What:** `GEMINI_API_KEY` in the machine environment returns `401 API key not valid (ACCESS_TOKEN_TYPE_UNSUPPORTED)` from generativelanguage.googleapis.com.
- **Effect:** Intake, rationale and sitrep run on deterministic mock triage / demo cache (`DEMO_CACHE=1`). The ADK pipeline structure is identical; only the LlmAgent calls are skipped.
- **Fix:** Create a key at https://aistudio.google.com/apikey (it starts with `AIza`), put `GEMINI_API_KEY=...` in `.env` at the repo root, then check it with
  `services/api/.venv/Scripts/python scripts/check_gemini.py`.
  Optional: refresh demo cache with real Gemini output: `services/api/.venv/Scripts/python scripts/build_demo_cache.py --live`.

## 2. Earth Engine not authenticated
- **What:** No Earth Engine credentials on the build machine (`~/.config/earthengine` missing), so the real Sentinel-1 export could not run overnight.
- **Effect:** The API uses the hand-drawn mock layers in `geo/exports/mock/` (Kasur/Sutlej). `/health` and the dashboard show `Satellite: mock`.
- **Fix (either):**
  - **Colab (Support 1):** open https://colab.research.google.com/github/M0hid-ai/rescuegrid/blob/main/geo/notebooks/flood_punjab_2025.ipynb, set `EE_PROJECT`, Run all, download the two files into `geo/exports/`.
  - **Terminal:** `services/api/.venv/Scripts/python -m pip install -r geo/requirements.txt`, then `services/api/.venv/Scripts/earthengine authenticate`, then
    `EE_PROJECT=<project> services/api/.venv/Scripts/python geo/scripts/ee_flood_export.py`
  - Then commit `geo/exports/flood_extent.geojson` + `geo/exports/buildings_grid.geojson`, and check that the demo points still fall inside/outside as intended:
    `services/api/.venv/Scripts/python -m pytest -q services/api/tests` (test_geo / test_e2e use seed coordinates). If the real extent differs, move the seed incident coordinates in `demo/seed.json` and rerun `scripts/make_placeholder_photos.py --force` + `scripts/build_demo_cache.py`.

