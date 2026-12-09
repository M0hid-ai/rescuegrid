# Blockers — RescueGrid by InitialCommitSiri

Things that could not be done unattended, and the exact fix. Everything below runs on mocks until fixed.

## 1. Gemini API key rejected (401)
- **What:** `GEMINI_API_KEY` in the machine environment returns `401 API key not valid (ACCESS_TOKEN_TYPE_UNSUPPORTED)` from generativelanguage.googleapis.com.
- **Effect:** Intake, rationale and sitrep run on deterministic mock triage / demo cache (`DEMO_CACHE=1`). The ADK pipeline structure is identical; only the LlmAgent calls are skipped.
- **Fix:** Create a key at https://aistudio.google.com/apikey (it starts with `AIza`), put `GEMINI_API_KEY=...` in `.env` at the repo root, then check it with
  `services/api/.venv/Scripts/python scripts/check_gemini.py`.
  Optional: refresh demo cache with real Gemini output: `services/api/.venv/Scripts/python scripts/build_demo_cache.py --live`.

