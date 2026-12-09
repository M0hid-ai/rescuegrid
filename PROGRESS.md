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

