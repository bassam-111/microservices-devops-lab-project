#!/usr/bin/env bash
# HPA scaling demo (rubric 6b): ramp load, watch replicas grow, then shrink.
set -euo pipefail
URL="$(minikube service frontend -n shopmicro --url)"
echo "Baseline:"; kubectl -n shopmicro get hpa; kubectl -n shopmicro get pods -l app=frontend
echo "Generating load against $URL ..."
python3 load/load_test.py --url "$URL" --levels 20,50,100 --duration 60 &
LOAD_PID=$!
for i in $(seq 1 12); do
  sleep 15
  echo "--- t=$((i*15))s ---"
  kubectl -n shopmicro get hpa frontend-hpa
  kubectl -n shopmicro top pods -l app=frontend || true
  kubectl -n shopmicro get pods -l app=frontend --no-headers | wc -l | xargs echo "frontend replicas:"
done
wait $LOAD_PID || true
echo "Load stopped. Watch scale-down (stabilisation window 120s):"
kubectl -n shopmicro get hpa -w
