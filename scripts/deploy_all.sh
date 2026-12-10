#!/usr/bin/env bash
# RescueGrid by InitialCommitSiri — deploy backend + website, then smoke-test the live demo.
# Prereqs: gcloud and firebase logged in, billing (Blaze) on the project, .env filled in.
# Usage:   bash scripts/deploy_all.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/_env.sh"
load_dotenv "$ROOT/.env"
PROJECT="${GCP_PROJECT_ID:?Set GCP_PROJECT_ID in .env}"

echo "== Checks"
gcloud auth print-access-token >/dev/null 2>&1 || { echo "Run: gcloud auth login"; exit 1; }
[ "$(gcloud billing projects describe "$PROJECT" --format='value(billingEnabled)' 2>/dev/null)" = "True" ] \
  || { echo "Billing is off for $PROJECT: Firebase console -> Upgrade -> Blaze (Cloud Run needs it)"; exit 1; }
firebase projects:list >/dev/null 2>&1 || { echo "Run: firebase login"; exit 1; }

echo "== Backend (Cloud Run)"
bash "$ROOT/scripts/deploy_api.sh"
API_URL="$(gcloud run services describe "${SERVICE:-rescuegrid-api}" --project "$PROJECT" --region "${REGION:-us-central1}" --format='value(status.url)')"

echo "== Website (Firebase Hosting)"
API_URL="$API_URL" bash "$ROOT/scripts/deploy_web.sh"

echo "== Smoke test"
if [ -f "$ROOT/services/api/.venv/Scripts/python.exe" ]; then VPY="$ROOT/services/api/.venv/Scripts/python"; else VPY="$ROOT/services/api/.venv/bin/python"; fi
"$VPY" "$ROOT/scripts/demo_replay.py" --api "$API_URL" --fast
curl -s -X POST "$API_URL/demo/reset" -H 'content-type: application/json' -d '{"with_incidents":true,"dispatch":true}' >/dev/null

echo
echo "Live:  https://$PROJECT.web.app/command/"
echo "API:   $API_URL/health"
