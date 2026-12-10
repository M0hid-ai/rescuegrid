#!/usr/bin/env bash
# RescueGrid by InitialCommitSiri — build the static Next.js app and deploy it to Firebase Hosting
# (default) or Vercel (HOST=vercel).
#
# Prereqs (one time):  npm i -g firebase-tools && firebase login     (or: npm i -g vercel && vercel login)
# Usage:               API_URL=https://rescuegrid-api-xxxx.a.run.app bash scripts/deploy_web.sh
#                      HOST=vercel API_URL=https://... bash scripts/deploy_web.sh
# NEXT_PUBLIC_* values come from .env at the repo root (Maps key, Firebase web config).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/_env.sh"
load_dotenv "$ROOT/.env"

HOST="${HOST:-firebase}"
PROJECT="${GCP_PROJECT_ID:-${NEXT_PUBLIC_FIREBASE_PROJECT_ID:-}}"
if [ "$HOST" = "vercel" ]; then
  command -v vercel >/dev/null || { echo "vercel CLI not found: npm i -g vercel"; exit 1; }
else
  command -v firebase >/dev/null || { echo "firebase CLI not found: npm i -g firebase-tools"; exit 1; }
  [ -n "$PROJECT" ] || { echo "Set GCP_PROJECT_ID in .env"; exit 1; }
fi
if [ -z "${API_URL:-}" ] && [ -n "$PROJECT" ] && command -v gcloud >/dev/null; then
  API_URL="$(gcloud run services describe "${SERVICE:-rescuegrid-api}" --project "$PROJECT" --region "${REGION:-us-central1}" --format='value(status.url)' 2>/dev/null || true)"
fi
[ -n "${API_URL:-}" ] || { echo "Set API_URL to the Cloud Run URL"; exit 1; }

# Write the build-time env for Next (gitignored).
ENV_OUT="$ROOT/apps/web/.env.production.local"
# Firebase config only when the API writes to Firestore; otherwise the site would listen to an empty database.
FIREBASE_KEYS=""
[ "${USE_FIRESTORE:-0}" = "1" ] && FIREBASE_KEYS="NEXT_PUBLIC_FIREBASE_API_KEY NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN NEXT_PUBLIC_FIREBASE_PROJECT_ID NEXT_PUBLIC_FIREBASE_APP_ID NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID NEXT_PUBLIC_FIREBASE_VAPID_KEY"
{
  echo "NEXT_PUBLIC_API_URL=$API_URL"
  for k in NEXT_PUBLIC_MAP_PROVIDER NEXT_PUBLIC_GOOGLE_MAPS_API_KEY NEXT_PUBLIC_GOOGLE_MAPS_MAP_ID \
           ${FIREBASE_KEYS}; do
    [ -n "${!k:-}" ] && echo "$k=${!k}"
  done
} > "$ENV_OUT"

cd "$ROOT/apps/web"
# Reinstall only when needed: npm ci wipes node_modules, which breaks a running dev server.
if [ ! -d node_modules ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
  npm ci --no-audit --no-fund
fi
# Values loaded from .env (e.g. NEXT_PUBLIC_API_URL=http://localhost:8080) would override the file above.
for v in $(compgen -e | grep "^NEXT_PUBLIC_"); do unset "$v"; done
npm run build
cd "$ROOT"

if [ "$HOST" = "vercel" ]; then
  # Deploy the prebuilt static export; a stable folder name keeps the same Vercel project.
  STAGE="$ROOT/.vercel-deploy/${VERCEL_PROJECT:-rescuegrid}"
  mkdir -p "$STAGE"
  find "$STAGE" -mindepth 1 -maxdepth 1 ! -name .vercel -exec rm -rf {} +
  cp -r "$ROOT/apps/web/out/." "$STAGE/"
  printf '{\n  "trailingSlash": true\n}\n' > "$STAGE/vercel.json"
  URL="$(cd "$STAGE" && vercel deploy --prod --yes 2>/dev/null | tail -1)"
  echo
  echo "Web deployed: $URL"
  echo "Production alias: https://${VERCEL_PROJECT:-rescuegrid}.vercel.app (if the name was free; see 'vercel ls')"
  exit 0
fi

TARGETS="hosting"
[ "${USE_FIRESTORE:-0}" = "1" ] && TARGETS="hosting,firestore:rules"
firebase deploy --only "$TARGETS" --project "$PROJECT" --non-interactive

echo
echo "Web deployed: https://$PROJECT.web.app"
echo "Open https://$PROJECT.web.app/command/ and press 'Reset demo'."
