#!/usr/bin/env bash
# Fault tolerance demo (rubric 6c): kill a pod, Kubernetes replaces it,
# the app stays available through the Service the whole time.
set -euo pipefail
URL="$(minikube service frontend -n shopmicro --url)"
echo "Before:"; kubectl -n shopmicro get pods -l app=frontend
curl -s "$URL/health"; echo
POD="$(kubectl -n shopmicro get pod -l app=frontend -o jsonpath='{.items[0].metadata.name}')"
echo "Deleting pod $POD ..."
kubectl -n shopmicro delete pod "$POD"
echo "Availability check during recovery:"
for i in $(seq 1 10); do curl -s -o /dev/null -w "attempt $i: HTTP %{http_code}\n" "$URL/health" || true; sleep 3; done
kubectl -n shopmicro rollout status deployment/frontend --timeout=180s
echo "After (replacement pod running):"; kubectl -n shopmicro get pods -l app=frontend
curl -s "$URL/health"; echo
