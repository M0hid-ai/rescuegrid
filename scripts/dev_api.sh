#!/usr/bin/env bash
# RescueGrid by InitialCommitSiri — run the FastAPI backend locally on :8080.
# Creates services/api/.venv on first run. Works in Git Bash (Windows), macOS and Linux.
set -euo pipefail
cd "$(dirname "$0")/../services/api"
PY=python3; command -v python3 >/dev/null 2>&1 && python3 -c "" 2>/dev/null || PY=python
if [ ! -d .venv ]; then
  "$PY" -m venv .venv
fi
if [ -f .venv/Scripts/python.exe ]; then VPY=.venv/Scripts/python; else VPY=.venv/bin/python; fi
"$VPY" -m pip install -q -r requirements-dev.txt
exec "$VPY" -m uvicorn app.main:app --reload --port "${PORT:-8080}"
