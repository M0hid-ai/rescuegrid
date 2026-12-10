# Progress — RescueGrid by InitialCommitSiri

One entry per phase.

## Phase 1: Repo + skeleton (done)
- Public repo `M0hid-ai/rescuegrid`; monorepo layout; `.gitignore`, `.env.example`, `.gitattributes`.
- JSON Schema contracts in `shared/schemas/` → Pydantic models (`scripts/gen_models.py`) + TS types (`npm run gen:types`).
- Hazard YAMLs: `flood` (live), `earthquake`, `heatwave`, `road_crash` (config previews), validated on load.
- Mock flood extent + 500 m buildings grid for Kasur/Sutlej (`geo/scripts/make_mock_geo.py`).
- `demo/seed.json` (Boat-1, Med-1, Rescue-1 + 3 demo incidents + 1 replay voice incident), placeholder photos with GPS EXIF, demo cache.
- Dockerfile (python:3.11-slim), `firebase.json`, `firestore.rules`, README, `docs/ARCHITECTURE.md`, `docs/GOOGLE_TECH.md`, `tasks/SUPPORT.md`.
- Local run: `bash scripts/dev_api.sh` + `bash scripts/dev_web.sh`.
- Went beyond stubs: endpoints return real pipeline output (see Phase 2).

## Phase 2: Backend (done)
- ADK tree: CommandAgent (custom BaseAgent) → IntakeAgent (LlmAgent, hazard schema) → VerifyAgent (shapely STRtree) → TriageAgent (Python score + LlmAgent rationale) → DispatchAgent (OR-Tools) ; SitrepAgent.
- OR-Tools VRP: capacity, skills via VehicleVar.SetValues, disjunction penalties, time dimension with priority-weighted soft bounds, PATH_CHEAPEST_ARC + GLS 2 s.
- Routes API computeRouteMatrix (cached, disk + memory) with boat legs (12 km/h) and haversine fallback (30 km/h).
- Store: in-memory or Firestore (firebase-admin), same interface. FCM push for changed assignments.
- Gemini: demo cache by SHA-256, circuit breaker, deterministic roman-Urdu/English mock triage.
- **Mocked:** Gemini (key returns 401, see BLOCKERS #1), Firestore (no credentials), Routes API (no key).
- **Tests:** 27 passed (priority, geo, solver incl. boat-only + capacity overflow, hazards, e2e: 3 photos → EXIF → /dispatch → all assigned, voice + team-status re-plans, sitrep schema).

## Phase 3: Earth Engine (done, run pending auth)
- `geo/scripts/ee_flood_export.py`: headless Sentinel-1 VV change detection (nearest-peak pass, same-orbit pre-event median, 50 m focal median, −3 dB change and −16 dB water thresholds, JRC permanent water and SRTM slope > 5° masks, connected-pixel cleanup), vectorised and simplified; Open Buildings v3 (conf ≥ 0.70) centroids counted per 500 m cell inside the flood.
- `geo/notebooks/flood_punjab_2025.ipynb`: generated from the script (`geo/scripts/build_notebook.py`) so the two never drift; self-contained for Colab with a geemap preview.
- Loader prefers `geo/exports/*.geojson` over `geo/exports/mock/*` (tested).
- **Mocked:** real exports. No EE credentials on this machine (BLOCKERS #2).
- **Tests:** 28 passed.

## Phase 4: Frontend (done)
- `/command`: full-screen map (flood extent, buildings-at-risk grid toggle, priority pins, team markers, road solid / boat dashed routes), ranked incident list (thumbnail, bilingual summary, satellite badge, rationale on expand), teams, Dispatch, sitrep, plan-version badge that flashes on re-plan, integration health chips, reset demo.
- `/report`: photo capture/upload, GPS → EXIF → manual pin (map tap or demo pins), Urdu/English toggle, voice-note mic, confirmation screen with agent trace.
- `/team?id=`: ordered stops with ETA and leg type, one-tap Google Maps navigation, status buttons (re-plan), "plan updated" banner + vibrate, FCM opt-in.
- `/hazards`: live flood + 3 config previews rendered from the YAML.
- "Show Google tech" toggle shows Powered-by labels on each component.
- Maps: Google Maps JS (`@vis.gl/react-google-maps`, Data layer + AdvancedMarker + Polylines) when a key is set, else Leaflet + OSM with identical layers.
- Live data: Firestore listeners (+ Anonymous Auth) when configured, else polling `GET /state`.
- Verified visually with headless Chrome (screenshots in `docs/screenshots/`). `next build` and eslint pass.
- Fixed during review: mock flood band was ~5 km off the real Sutlej course → realigned; demo points moved; maps follow late GPS fixes; no hardcoded hazard in the dashboard.
- **Mocked:** Google Maps (no key → Leaflet), Firestore (→ polling).

## Phase 5: Voice (done, live test pending a valid key)
- `POST /voice/token` mints a single-use Gemini Live **ephemeral token** (v1alpha) locked to `GEMINI_LIVE_MODEL`, a calm bilingual system instruction and the `create_incident` tool (schema built from the hazard's triage fields).
- Browser (`LiveVoice.tsx`): `@google/genai` Live session with the token, AudioWorklet mic capture → 16 kHz PCM, 24 kHz playback with barge-in, live transcript for caller and agent. On `create_incident` it posts `/voice/incident` with device GPS/pin and returns a tool response, so the agent can confirm to the caller.
- Fallback: when Gemini is unavailable (checked via `/health`) or Live fails, the mic records a voice note → `POST /voice/note` → IntakeAgent reads the audio → same structured triage.
- `scripts/check_gemini.py` checks the key, both model IDs and token minting.
- **Mocked:** Live is untestable tonight (key 401, BLOCKERS #1). The voice-note path runs end to end on mock triage.
- **Tests:** 33 passed (incl. LiveConnectConfig / CreateAuthTokenConfig validation against SDK types, voice-note e2e).

## Phase 6: Deploy (scripts ready, not deployed)
- `scripts/deploy_api.sh`: stages a minimal context and runs `gcloud run deploy --source` (free-tier services only, min 0 / max 1 instance, secrets via a temp env file). Prints the URL.
- `scripts/deploy_web.sh`: writes `NEXT_PUBLIC_*` from `.env`, runs `npm ci && npm run build`, then `firebase deploy --only hosting` (+ Firestore rules when `USE_FIRESTORE=1`).
- Verified: the staged build context runs the app standalone (health, reset, cache hits, media). Bash syntax checked; `.env` loader tested.
- **Blocked:** gcloud and firebase CLIs not installed or logged in (BLOCKERS #3, exact steps there). No live URLs yet.

## Phase 7: Polish (done)
- `docs/DEMO_SCRIPT.md`: 3-minute script with timings, who does what, exact Urdu line for the live call, and failure fallbacks.
- `docs/QA_CHECKLIST.md`: device-by-device checklist for Support 2.
- `demo/CREDITS.md`: placeholder photo credits plus the swap-in procedure.
- README complete: pitch, problem, how it works, architecture, Google tech table, screenshots, run, fallbacks, deploy, repo map, team.
- `scripts/demo_replay.py`: plays the demo against the API (doubles as a post-deploy smoke test). It caught a real demo flaw (new critical call unassigned because Boat-1 was full), fixed by adding Boat-2 (DECISIONS #16).


## Phase 8: Extras (done)
- Tests: 33 → 46. New ones cover the ADK LLM path offline (`before_model_callback`), the event loop staying free during a solve (`test_concurrency`: fails without the `asyncio.to_thread` fix), the Routes matrix (requests, caching, fallback), FCM targeting and links, and the Gemini circuit breaker.
- Fixed: the OR-Tools solve blocked the event loop; it now runs in a worker thread.
- Fixed: FCM web-push links were relative; they now use `WEB_ORIGIN` and are only sent over HTTPS.
- Fixed: voice notes are now recorded as 16 kHz WAV through the PCM worklet, which works the same in Chrome and Safari. Previously they were webm or mp4 depending on the browser.
- Fixed: a single rejected upload (400/413/415) no longer switches Gemini off for everyone. Only auth, quota, network and unknown-model errors open the breaker.
- CI (`.github/workflows/ci.yml`): API tests on Python 3.11, web lint and build on Node 22.
- The mock flood band now follows the real Sutlej course below Hussainiwala, and the demo points were moved to match.

## Morning handoff

### What works now (offline, no keys)
- The whole demo, end to end, with `DEMO_CACHE=1`: photo or voice report → location check against the flood extent → ADK agent pipeline (Intake → Verify → Triage → Dispatch → Sitrep) → OR-Tools plan with boats for flooded points → live re-plan on new calls and team status changes → sitrep.
- Pages: `/command` (dashboard), `/report` (photo + voice), `/team?id=boat-2` (crew phone), `/hazards`.
- `scripts/demo_replay.py` replays the demo script against any API and checks the result. It passes locally.
- 46 API tests, eslint, `next build`, and green CI on `main`.

### What is mocked, and what turns it on
| Piece | Now | Turns real when |
|---|---|---|
| Gemini (intake, rationale, sitrep) | Deterministic mock triage + demo cache | A valid `GEMINI_API_KEY` in `.env` |
| Gemini Live voice | Voice-note fallback (also mock triage) | Same key; `GEMINI_LIVE_MODEL` must be a Live model |
| Earth Engine flood extent | Hand-traced Sutlej band in `geo/exports/mock/` | Real `geo/exports/flood_extent.geojson` + `buildings_grid.geojson` (takes priority automatically) |
| Routes API travel times | Haversine at 30 km/h road / 12 km/h boat | `GOOGLE_ROUTES_API_KEY` |
| Google Maps | Leaflet + OpenStreetMap | `NEXT_PUBLIC_GOOGLE_MAPS_API_KEY` + `NEXT_PUBLIC_MAP_PROVIDER=google` |
| Firestore realtime + FCM push | In-memory store, polling every 2 s | `USE_FIRESTORE=1` + Firebase web config |
| Hosting | Local only | Both deploy scripts |

### Live URLs
None yet. Nothing could be deployed overnight because gcloud and firebase need an interactive login (BLOCKERS #3). After step 4 below:
- Web: `https://<PROJECT_ID>.web.app`
- API: `https://rescuegrid-api-<hash>-uc.a.run.app` (printed by `deploy_api.sh`)

### To-do for Mohid, in order
All commands run from the repo root in **Git Bash**.

1. **Gemini key (5 min).** Create a key at https://aistudio.google.com/apikey and put it in `.env`:
   ```bash
   cp -n .env.example .env        # only if .env does not exist yet
   # edit .env: GEMINI_API_KEY=AIza...
   services/api/.venv/Scripts/python scripts/check_gemini.py
   ```
   If a model ID is rejected, set `GEMINI_MODEL` / `GEMINI_LIVE_MODEL` in `.env` to IDs listed by the script, then rerun it.
2. **Check locally with real Gemini (5 min).**
   ```bash
   bash scripts/dev_api.sh          # terminal 1 → http://localhost:8080/health
   bash scripts/dev_web.sh          # terminal 2 → http://localhost:3000/command
   services/api/.venv/Scripts/python scripts/demo_replay.py --api http://localhost:8080
   ```
   Then try a live Urdu call on http://localhost:3000/report.
3. **Install the CLIs and log in (10 min).**
   ```bash
   # Google Cloud CLI: https://cloud.google.com/sdk/docs/install
   gcloud auth login
   gcloud config set project <PROJECT_ID>
   npm i -g firebase-tools
   firebase login
   ```
   In the Firebase console, add Firebase to the same project and create a Web app. Copy its config into the `NEXT_PUBLIC_FIREBASE_*` lines in `.env`.
4. **Deploy (10 min).** In `.env` set `GCP_PROJECT_ID=<PROJECT_ID>`, `WEB_ORIGIN=https://<PROJECT_ID>.web.app` and `CORS_ORIGINS=https://<PROJECT_ID>.web.app,https://<PROJECT_ID>.firebaseapp.com,http://localhost:3000`. Then:
   ```bash
   bash scripts/deploy_api.sh                                  # prints the Cloud Run URL
   API_URL=<cloud run url> bash scripts/deploy_web.sh
   services/api/.venv/Scripts/python scripts/demo_replay.py --api <cloud run url>
   ```
   Paste both URLs at the top of `README.md` and in `tasks/SUPPORT.md`, then commit `docs: add live URLs`.
   Shortcut: `bash scripts/deploy_all.sh` checks logins and billing, deploys both, runs the replay against the live API and resets the demo.
5. **Maps + Routes keys (10 min).** Create the two restricted keys as listed in BLOCKERS #3 (the browser key is limited to the Maps JavaScript API and your web.app referrers; the server key to the Routes API). Put them in `.env`, set `NEXT_PUBLIC_MAP_PROVIDER=google`, then rerun both deploy scripts.
6. **Firestore + push (optional, 10 min).** Set `USE_FIRESTORE=1` in `.env`, turn on Anonymous sign-in, create a Web Push certificate and put it in `NEXT_PUBLIC_FIREBASE_VAPID_KEY`, then rerun both deploy scripts. Test it by opening `/team?id=boat-2` on a phone, tapping "Enable push alerts", and changing a team status on the dashboard.
7. **Real flood map (Support 1, or you, 20 min).** Use Colab (link in BLOCKERS #2), or run it from the terminal:
   ```bash
   services/api/.venv/Scripts/python -m pip install -r geo/requirements.txt
   services/api/.venv/Scripts/earthengine authenticate
   EE_PROJECT=<PROJECT_ID> services/api/.venv/Scripts/python geo/scripts/ee_flood_export.py
   services/api/.venv/Scripts/python -m pytest -q services/api/tests
   ```
   If the geo or e2e tests fail, the real extent doesn't match the demo points. Move the incident coordinates in `demo/seed.json` and rerun steps 8 and 4.
8. **Real photos (Support 2).** Replace the placeholders in `demo/photos/` (licensed images, credits in `demo/CREDITS.md`), then:
   ```bash
   services/api/.venv/Scripts/python scripts/write_exif.py
   services/api/.venv/Scripts/python scripts/build_demo_cache.py --live
   ```
   Commit the photos and `demo/cache/` together.
9. **Rehearse.** Follow `docs/DEMO_SCRIPT.md` on the deployed URLs, and have Support 2 work through `docs/QA_CHECKLIST.md` on real phones. Before going on stage, press "Reset demo" on the dashboard.

### Known risks
- `POST /demo/reset` is public. Anyone with the API URL can reset the demo. That's acceptable for judging, but don't share the API URL widely.
- Firestore rules allow public reads of the 5 demo collections (no client writes). This is documented and intended for the demo only.
- Routes are drawn as straight legs. `route_polyline` is not requested, which keeps Routes usage at matrix-only.
- Cloud Run is capped at 1 instance (3 with Firestore). The in-memory store needs a single instance.
