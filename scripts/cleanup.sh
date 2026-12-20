#!/usr/bin/env bash
# Cleanup (rubric stage 8): delayed removal of Docker + Kubernetes resources.
# Usage: CLEANUP_DELAY_MINUTES=10 DOCKERHUB_USER=<you> ./scripts/cleanup.sh
set -euo pipefail
DELAY="${CLEANUP_DELAY_MINUTES:-10}"
echo "Waiting $DELAY minute(s) for verification before cleanup (Ctrl+C to abort)..."
sleep $((DELAY * 60))
docker compose down -v --rmi local || true
if [ -n "${DOCKERHUB_USER:-}" ]; then
  for svc in frontend product-service order-service user-service; do
    docker rmi "$DOCKERHUB_USER/$svc:latest" || true
  done
fi
kubectl delete namespace shopmicro --ignore-not-found
kubectl delete pv postgres-pv --ignore-not-found
kubectl delete clusterrolebinding prometheus --ignore-not-found
kubectl delete clusterrole prometheus --ignore-not-found
echo "Cleanup complete. Verify with: kubectl get all -n shopmicro; docker images"
