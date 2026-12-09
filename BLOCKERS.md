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

## 3. Deployment: gcloud and firebase CLIs not installed or authenticated
- **What:** Neither `gcloud` nor `firebase` is installed on the build machine, and both need an interactive browser login, so nothing was deployed overnight.
- **Effect:** No live URLs yet. Everything runs locally (`bash scripts/dev_api.sh` + `bash scripts/dev_web.sh`).
- **Fix (about 10 minutes):**
  1. Install the Google Cloud CLI: https://cloud.google.com/sdk/docs/install, then `gcloud auth login` and `gcloud config set project <PROJECT_ID>`.
  2. `npm i -g firebase-tools`, then `firebase login`. In the Firebase console, add Firebase to the same GCP project and create a **Web app** (gives the `NEXT_PUBLIC_FIREBASE_*` values).
  3. Put `GCP_PROJECT_ID=<PROJECT_ID>` (and any keys you have) in `.env` at the repo root.
  4. `bash scripts/deploy_api.sh`: builds via Cloud Build and deploys `rescuegrid-api` to Cloud Run (us-central1, min 0 / max 1 instance, 1 GiB). It prints the URL.
  5. `API_URL=<that URL> bash scripts/deploy_web.sh`: builds the static site and deploys Firebase Hosting → `https://<PROJECT_ID>.web.app`.
  6. Paste both URLs at the top of README.md.
- **Firestore + FCM (optional, after the above):** in `.env` set `USE_FIRESTORE=1`. Enable Anonymous sign-in (Firebase console → Authentication → Sign-in method). Create a Web Push certificate (Project settings → Cloud Messaging → Web Push certificates → `NEXT_PUBLIC_FIREBASE_VAPID_KEY`). Re-run both deploy scripts. Cloud Run uses its default service account, so no key file is needed in production.
- **Maps keys:** create two keys in Google Cloud console → APIs & Services → Credentials:
  - `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY`: restrict to the **Maps JavaScript API** and to HTTP referrers `https://<PROJECT_ID>.web.app/*`, `https://<PROJECT_ID>.firebaseapp.com/*`, `http://localhost:3000/*`. Set `NEXT_PUBLIC_MAP_PROVIDER=google`.
  - `GOOGLE_ROUTES_API_KEY`: restrict to the **Routes API** only (server key, used by Cloud Run).
  - Optional `NEXT_PUBLIC_GOOGLE_MAPS_MAP_ID`: a vector Map ID for Advanced Markers (otherwise `DEMO_MAP_ID` is used).

