#!/usr/bin/env bash
# RescueGrid by InitialCommitSiri — run the Next.js web app locally on :3000 (expects the API on :8080).
set -euo pipefail
cd "$(dirname "$0")/../apps/web"
[ -d node_modules ] || npm install
exec npm run dev
