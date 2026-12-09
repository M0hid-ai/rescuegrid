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
