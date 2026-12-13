#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PROJECT_ID="${1:?Usage: bash deploy-cloud-run.sh YOUR_PROJECT_ID}"
REGION="asia-south1"
SERVICE="pagebrief-assessment"
ACCOUNT="pagebrief-assessment"
SECRET="pagebrief-assessment-gemini-key"
SA="${ACCOUNT}@${PROJECT_ID}.iam.gserviceaccount.com"
echo "Target: project=$PROJECT_ID, region=$REGION, service=$SERVICE"
read -r -p 'Deploy a public service in this billing-enabled project? Type YES: ' CONFIRM
[[ "$CONFIRM" == YES ]] || exit 1
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com iam.googleapis.com --project="$PROJECT_ID"
if ! gcloud iam service-accounts describe "$SA" --project="$PROJECT_ID" >/dev/null 2>&1; then
  gcloud iam service-accounts create "$ACCOUNT" --display-name="PageBrief assessment runtime" --project="$PROJECT_ID"
fi
if ! gcloud secrets describe "$SECRET" --project="$PROJECT_ID" >/dev/null 2>&1; then
  read -r -s -p 'Enter Gemini API key (hidden): ' KEY; echo
  [[ -n "$KEY" ]] || { echo 'API key required'; exit 1; }
  printf '%s' "$KEY" | gcloud secrets create "$SECRET" --replication-policy=automatic --data-file=- --project="$PROJECT_ID"
  unset KEY
fi
gcloud secrets add-iam-policy-binding "$SECRET" --member="serviceAccount:$SA" --role=roles/secretmanager.secretAccessor --project="$PROJECT_ID" >/dev/null
gcloud run deploy "$SERVICE" --source=. --project="$PROJECT_ID" --region="$REGION" --service-account="$SA" --allow-unauthenticated --min-instances=0 --max-instances=1 --cpu=1 --memory=256Mi --concurrency=4 --timeout=90s --set-secrets="GEMINI_API_KEY=${SECRET}:latest"
gcloud run services describe "$SERVICE" --project="$PROJECT_ID" --region="$REGION" --format='value(status.url)'
