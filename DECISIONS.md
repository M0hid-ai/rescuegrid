# Decisions — RescueGrid by InitialCommitSiri

Decisions made during the build, with the reason. Newest at the bottom.

| # | Decision | Why |
|---|----------|-----|
| 1 | The repo root is the `InitialCommitSiri/` folder itself (no nested `rescuegrid/` dir); the GitHub repo is named `rescuegrid`. | The folder was empty, and one fewer nesting level keeps paths short. |
| 2 | Hazard-specific triage fields live under `incident.triage.hazard_fields` (free-form object, validated against the hazard YAML's `triage_fields`). | Keeps the Incident schema hazard-agnostic; adding a hazard needs no schema change. |
| 3 | Added `plan.schema.json` for the `meta/plan` document, and optional `stops[].lat/lng` + `path[]` on Assignment. | The team page and map need coordinates without a second lookup; the boat vs road leg type must be drawn. |
| 4 | Demo AOI = Kasur district along the Sutlej (≈30.85–31.15 N, 74.15–74.65 E). | One of the worst-hit stretches in the Aug–Sep 2025 Punjab floods, close to Lahore, and has clear river geometry. Support 1 can change it in the notebook parameters. |
| 5 | Local dev uses Python 3.13 (the only interpreter installed); the Dockerfile pins `python:3.11-slim` as the brief requires. | No Python 3.11 on the build machine, and installing a global interpreter was out of scope. All pinned deps publish 3.11 and 3.13 wheels. |
| 6 | Next.js 16.5 (latest from create-next-app) with `output: 'export'`. | Brief requires static export; latest stable. |
| 7 | Default `GEMINI_MODEL=gemini-3.8-flash`, `GEMINI_LIVE_MODEL=gemini-3.1-flash-live-preview` (env-overridable). | The provided key returned 401, so models couldn't be listed live. These are the defaults referenced by the installed google-adk 2.16 (`adk create`) and google-genai 3.8 Live tests (Gemini API backend). |
| 8 | `/voice/token` mints Gemini Live **ephemeral tokens** (`client.auth_tokens.create`, v1alpha), locked to the Live model + system instruction. | Supported by google-genai 3.8, so no WebSocket proxy is needed and the browser never sees the API key. |
| 9 | The agent tree is a custom ADK `BaseAgent` (CommandAgent) that runs sub-agents in a fixed order. Intake/Triage-rationale/Sitrep are `LlmAgent`s with `output_schema`; Verify and Dispatch are deterministic `BaseAgent`s that call Python tools. | "The LLM parses and explains; Python decides." Deterministic steps never depend on an LLM choosing to call a tool. |
| 10 | Cloud Run deploy uses `gcloud run deploy --source` on a staged copy (Dockerfile at its root) instead of local Docker. | Docker isn't installed; the brief needs a repo-root build context (shared/, geo/, demo/). Cloud Build and Artifact Registry stay within free tiers for one small image. |
| 11 | Cloud Run `max-instances=1` while `USE_FIRESTORE=0`; `min-instances=0`; region `us-central1`. | The in-memory store must not be split across instances; scale to zero keeps cost at $0. After a cold start, press "Reset demo". |
| 12 | Secrets reach Cloud Run as env vars from a temp YAML file built from `.env` (no Secret Manager). | Simplest $0 path for a hackathon; never committed or echoed. Move to Secret Manager for production. |
| 13 | Firestore rules allow public **reads** of the five demo collections and **no client writes**; all writes go through firebase-admin. | Browsers only need listeners; this is permissive for the demo but can't be vandalised. |
| 14 | Uploaded media is stored on the API's local disk and served from `/media/*`. | Ephemeral on Cloud Run, which is fine for the demo; avoids Cloud Storage setup. Demo photos are also served from `demo/photos`. |
| 15 | Mock flood band traced along the Sutlej from the OSM basemap (Overpass refused automated queries). | The first hand-drawn band was ~5 km off the river; credibility in the pitch matters. |
| 16 | Added **Boat-2** (capacity 8, south depot) to `demo/seed.json` beyond the three teams in the brief. | With only Boat-1 (capacity 8) already carrying 8 people, the solver correctly dropped the new 12-person critical school call, which broke the demo's key moment. Two boats is realistic for Rescue 1122 and shows the re-plan assigning the new #1. |
| 17 | Gemini calls get a 15 s per-request deadline (`GEMINI_TIMEOUT_S`, Google's minimum is 10 s); overload/timeout errors pause Gemini for 60 s, hard errors for 300 s. | Under load `gemini-3.8-flash` took up to 98 s for one call, which would freeze a report on stage. Falling back to cache/mock keeps the demo moving. `gemini-3.6-flash` measured ~3.5 s and is a good `GEMINI_MODEL` for the demo. |
