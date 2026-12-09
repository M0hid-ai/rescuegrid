#!/usr/bin/env bash
# RescueGrid by InitialCommitSiri — run backend tests (offline, deterministic).
set -euo pipefail
cd "$(dirname "$0")/../services/api"
if [ -f .venv/Scripts/python.exe ]; then VPY=.venv/Scripts/python; else VPY=.venv/bin/python; fi
exec "$VPY" -m pytest -q "$@"
