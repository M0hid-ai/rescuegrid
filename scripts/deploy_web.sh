#!/usr/bin/env bash
# RescueGrid by InitialCommitSiri — build the static Next.js app and deploy it to Firebase Hosting.
#
# Prereqs (one time):  npm i -g firebase-tools && firebase login
# Usage:               API_URL=https://rescuegrid-api-xxxx.a.run.app bash scripts/deploy_web.sh
# NEXT_PUBLIC_* values come from .env at the repo root (Maps key, Firebase web config).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/_env.sh"
load_dotenv "$ROOT/.env"

command -v firebase >/dev/null || { echo "firebase CLI not found: npm i -g firebase-tools"; exit 1; }
PROJECT="${GCP_PROJECT_ID:-${NEXT_PUBLIC_FIREBASE_PROJECT_ID:-}}"
[ -n "$PROJECT" ] || { echo "Set GCP_PROJECT_ID in .env"; exit 1; }
if [ -z "${API_URL:-}" ] && command -v gcloud >/dev/null; then
  API_URL="$(gcloud run services describe "${SERVICE:-rescuegrid-api}" --project "$PROJECT" --region "${REGION:-us-central1}" --format='value(status.url)' 2>/dev/null || true)"
fi
[ -n "${API_URL:-}" ] || { echo "Set API_URL to the Cloud Run URL"; exit 1; }

# Write the build-time env for Next (gitignored).
ENV_OUT="$ROOT/apps/web/.env.production.local"
{
  echo "NEXT_PUBLIC_API_URL=$API_URL"
  for k in NEXT_PUBLIC_MAP_PROVIDER NEXT_PUBLIC_GOOGLE_MAPS_API_KEY NEXT_PUBLIC_GOOGLE_MAPS_MAP_ID \
           NEXT_PUBLIC_FIREBASE_API_KEY NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN NEXT_PUBLIC_FIREBASE_PROJECT_ID \
           NEXT_PUBLIC_FIREBASE_APP_ID NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID NEXT_PUBLIC_FIREBASE_VAPID_KEY; do
    [ -n "${!k:-}" ] && echo "$k=${!k}"
  done
} > "$ENV_OUT"

cd "$ROOT/apps/web"
npm ci --no-audit --no-fund
npm run build
cd "$ROOT"
TARGETS="hosting"
[ "${USE_FIRESTORE:-0}" = "1" ] && TARGETS="hosting,firestore:rules"
firebase deploy --only "$TARGETS" --project "$PROJECT" --non-interactive

echo
echo "Web deployed: https://$PROJECT.web.app"
echo "Open https://$PROJECT.web.app/command/ and press 'Reset demo'."
