#!/usr/bin/env bash
# Rolling update demo (rubric 6d): deploy v2 with zero downtime
# (maxSurge=1, maxUnavailable=0), verify, then roll back.
set -euo pipefail
URL="$(minikube service frontend -n shopmicro --url)"
echo "Current version:"; curl -s "$URL/version"; echo
kubectl -n shopmicro set env deployment/frontend APP_VERSION=2.0.0
echo "Watching rollout (app must stay reachable):"
for i in $(seq 1 10); do curl -s -o /dev/null -w "attempt $i: HTTP %{http_code}\n" "$URL/health" || true; sleep 3; done
kubectl -n shopmicro rollout status deployment/frontend --timeout=180s
kubectl -n shopmicro rollout history deployment/frontend
echo "New version:"; curl -s "$URL/version"; echo
echo "Rolling back to previous revision..."
kubectl -n shopmicro rollout undo deployment/frontend
kubectl -n shopmicro rollout status deployment/frontend --timeout=180s
echo "Rolled-back version:"; curl -s "$URL/version"; echo
