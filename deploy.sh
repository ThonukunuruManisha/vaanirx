#!/usr/bin/env bash
set -e

PROJECT="project-50446650-ad20-466e-aea"
REGION="us-central1"
SERVICE="vaanirx-backend"

echo "============================================"
echo " VaaniRx — Deploy to Google Cloud"
echo "============================================"

# 1. Build & deploy backend to Cloud Run
echo ""
echo "▶ Building and deploying backend to Cloud Run..."
gcloud builds submit \
  --tag "gcr.io/${PROJECT}/${SERVICE}" \
  --project "${PROJECT}"

gcloud run deploy "${SERVICE}" \
  --image "gcr.io/${PROJECT}/${SERVICE}" \
  --platform managed \
  --region "${REGION}" \
  --allow-unauthenticated \
  --set-env-vars "GOOGLE_CLOUD_PROJECT=${PROJECT},GOOGLE_CLOUD_LOCATION=global" \
  --memory 2Gi \
  --cpu 2 \
  --min-instances 1 \
  --max-instances 3 \
  --timeout 3600 \
  --project "${PROJECT}"

BACKEND_URL=$(gcloud run services describe "${SERVICE}" \
  --platform managed \
  --region "${REGION}" \
  --format "value(status.url)" \
  --project "${PROJECT}")

echo "✓ Backend deployed: ${BACKEND_URL}"

# 2. Build frontend
echo ""
echo "▶ Building frontend..."
npm --prefix frontend install --silent
npm --prefix frontend run build

# 3. Deploy frontend to Firebase Hosting
echo ""
echo "▶ Deploying frontend to Firebase Hosting..."
npx firebase-tools deploy --only hosting --project "${PROJECT}"

HOSTING_URL="https://${PROJECT}.web.app"
echo ""
echo "============================================"
echo " ✓ DEPLOYED SUCCESSFULLY"
echo "============================================"
echo " Frontend (HTTPS): ${HOSTING_URL}"
echo " Backend API:      ${BACKEND_URL}"
echo ""
echo " Share this link with judges:"
echo " ${HOSTING_URL}"
echo "============================================"
