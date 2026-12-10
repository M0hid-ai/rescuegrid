#!/usr/bin/env bash
# RescueGrid by InitialCommitSiri — deploy the FastAPI + ADK backend to Cloud Run (free tier settings).
#
# Prereqs (one time):  gcloud auth login && gcloud config set project <PROJECT_ID>
# Usage:               bash scripts/deploy_api.sh
# Reads .env at the repo root (GEMINI_API_KEY, GOOGLE_ROUTES_API_KEY, GCP_PROJECT_ID, USE_FIRESTORE, ...).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/_env.sh"
load_dotenv "$ROOT/.env"

command -v gcloud >/dev/null || { echo "gcloud not found: install https://cloud.google.com/sdk/docs/install"; exit 1; }
PROJECT="${GCP_PROJECT_ID:-$(gcloud config get-value project 2>/dev/null)}"
[ -n "$PROJECT" ] || { echo "Set GCP_PROJECT_ID in .env or run: gcloud config set project <id>"; exit 1; }
REGION="${REGION:-us-central1}"
SERVICE="${SERVICE:-rescuegrid-api}"
USE_FS="${USE_FIRESTORE:-0}"

echo "Project: $PROJECT  Region: $REGION  Service: $SERVICE  Firestore: $USE_FS"
gcloud auth print-access-token >/dev/null 2>&1 || { echo "Not logged in: run gcloud auth login"; exit 1; }

# Free-tier services only (no billing changes).
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com --project "$PROJECT"
if [ "$USE_FS" = "1" ]; then
  gcloud services enable firestore.googleapis.com --project "$PROJECT"
  gcloud firestore databases describe --project "$PROJECT" >/dev/null 2>&1 || \
    gcloud firestore databases create --location="${FIRESTORE_LOCATION:-nam5}" --project "$PROJECT"
fi

# New projects: source builds run as the Compute default service account, which needs run.builder.
PNUM="$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')"
gcloud projects add-iam-policy-binding "$PROJECT" \
  --member="serviceAccount:${PNUM}-compute@developer.gserviceaccount.com" \
  --role="roles/run.builder" --condition=None --quiet >/dev/null

# Stage a minimal build context with the Dockerfile at its root.
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT
mkdir -p "$STAGE/services/api" "$STAGE/geo"
cp -r "$ROOT/shared" "$STAGE/shared"
cp -r "$ROOT/demo" "$STAGE/demo"
cp -r "$ROOT/geo/exports" "$STAGE/geo/exports"
cp -r "$ROOT/services/api/app" "$STAGE/services/api/app"
cp "$ROOT/services/api/requirements.txt" "$STAGE/services/api/requirements.txt"
cp "$ROOT/services/api/Dockerfile" "$STAGE/Dockerfile"
find "$STAGE" -name "__pycache__" -type d -prune -exec rm -rf {} +

# Env vars via a temp file (keeps secrets off the command line and out of the repo).
ENVFILE="$STAGE/.cloudrun-env.yaml"
{
  echo "DEMO_CACHE: \"${DEMO_CACHE:-1}\""
  echo "DEMO_AUTOLOAD: \"${DEMO_AUTOLOAD:-1}\""
  echo "HAZARD: \"${HAZARD:-flood}\""
  echo "USE_FIRESTORE: \"$USE_FS\""
  echo "GCP_PROJECT_ID: \"$PROJECT\""
  echo "CORS_ORIGINS: \"${CORS_ORIGINS_PROD:-https://$PROJECT.web.app,https://$PROJECT.firebaseapp.com,http://localhost:3000}\""
  echo "WEB_ORIGIN: \"${WEB_ORIGIN:-https://$PROJECT.web.app}\""
  echo "CORS_ORIGIN_REGEX: '${CORS_ORIGIN_REGEX:-https://rescuegrid(-[a-z0-9-]+)?\\.vercel\\.app}'"
  [ -n "${GEMINI_MODEL:-}" ] && echo "GEMINI_MODEL: \"$GEMINI_MODEL\""
  [ -n "${GEMINI_LIVE_MODEL:-}" ] && echo "GEMINI_LIVE_MODEL: \"$GEMINI_LIVE_MODEL\""
  [ -n "${GEMINI_TIMEOUT_S:-}" ] && echo "GEMINI_TIMEOUT_S: \"$GEMINI_TIMEOUT_S\""
  [ -n "${GEMINI_API_KEY:-}" ] && echo "GEMINI_API_KEY: \"$GEMINI_API_KEY\""
  [ -n "${GOOGLE_ROUTES_API_KEY:-}" ] && echo "GOOGLE_ROUTES_API_KEY: \"$GOOGLE_ROUTES_API_KEY\""
} > "$ENVFILE"

# One instance keeps the in-memory store consistent and the bill inside the free tier.
# Raise MAX_INSTANCES only with USE_FIRESTORE=1 and a budget that allows it.
MAXI="${MAX_INSTANCES:-1}"
gcloud run deploy "$SERVICE" \
  --project "$PROJECT" --region "$REGION" \
  --source "$STAGE" \
  --allow-unauthenticated \
  --env-vars-file "$ENVFILE" \
  --memory 1Gi --cpu 1 --timeout 120 \
  --min-instances 0 --max-instances "$MAXI" \
  --quiet

# Keep only the newest images so Artifact Registry stays inside the 0.5 GB free tier.
POLICY="$STAGE/ar-cleanup.json"
cat > "$POLICY" <<'JSON'
[
  {"name": "keep-newest-2", "action": {"type": "Keep"}, "mostRecentVersions": {"keepCount": 2}},
  {"name": "delete-rest", "action": {"type": "Delete"}, "condition": {"tagState": "any"}}
]
JSON
gcloud artifacts repositories set-cleanup-policies cloud-run-source-deploy \
  --project "$PROJECT" --location "$REGION" --policy "$POLICY" --no-dry-run --quiet >/dev/null 2>&1 \
  && echo "Artifact Registry cleanup policy set (keep newest 2 images)" \
  || echo "Note: could not set the Artifact Registry cleanup policy; delete old images by hand if storage grows"

URL="$(gcloud run services describe "$SERVICE" --project "$PROJECT" --region "$REGION" --format='value(status.url)')"
echo
echo "API deployed: $URL"
echo "Health:       curl $URL/health"
echo "Next:         API_URL=$URL bash scripts/deploy_web.sh"
