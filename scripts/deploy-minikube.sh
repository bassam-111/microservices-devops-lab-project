#!/usr/bin/env bash
# Deploy app + monitoring to Minikube. Usage: DOCKERHUB_USER=<you> ./scripts/deploy-minikube.sh
set -euo pipefail
: "${DOCKERHUB_USER:?Set DOCKERHUB_USER to your DockerHub username}"
TAG="${IMAGE_TAG:-latest}"
minikube status >/dev/null 2>&1 || minikube start --driver=docker --cpus=2 --memory=4096
minikube addons enable metrics-server
sed -i "s|DOCKERHUB_USER/|$DOCKERHUB_USER/|g; s|:latest|:$TAG|g" k8s/0[4-7]-*.yaml
kubectl apply -f k8s/
kubectl apply -f monitoring/k8s-rbac.yaml -f monitoring/k8s-prometheus.yaml -f monitoring/k8s-grafana.yaml
for d in postgres frontend product-service order-service user-service prometheus grafana; do
  kubectl -n shopmicro rollout status "deployment/$d" --timeout=300s
done
kubectl -n shopmicro get pods,svc,hpa,pv,pvc
echo "Frontend : $(minikube service frontend -n shopmicro --url)"
echo "Grafana  : $(minikube service grafana -n shopmicro --url)  (admin/admin)"
echo "Prometheus: $(minikube service prometheus -n shopmicro --url)"
