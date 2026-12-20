# Screenshots Checklist — capture these on EC2 / Jenkins / Minikube

Every rubric item below maps to ONE screenshot + the exact command/screen that
produces it. Tick them off in order; paste each into the matching placeholder
box in `Zafar_SP23-BAI-008_LabProject_Report.docx`. Total capture time once the
pipeline is green: ~30–45 minutes. **Do not fake or reuse screenshots.**

## Stage 1 — Code Fetch [3]
- [ ] **S1. GitHub repository** — repo home page showing `Jenkinsfile`, `services/`, `k8s/`, `monitoring/`.
- [ ] **S2. GitHub webhook** — Repo → Settings → Webhooks → your webhook → "Recent Deliveries" showing a green ✓ 200 delivery after a `git push`.
- [ ] **S3. Jenkins Stage 1 console** — build Console Output showing Repository / Branch / Commit / checkout status lines.

## Stage 2 — Code Build [3]
- [ ] **S4. Jenkins Stage 2 console** — "Building frontend / product-service / order-service / user-service" + "All microservices built successfully."

## Stage 3 — Unit Testing [4]
- [ ] **S5. Jenkins test results** — build page → Test Result graph (24 tests, 0 failures) or the Stage 3 console with `passed` lines per service.

## Stage 4 — Docker Images [4]
- [ ] **S6. DockerHub repositories** — hub.docker.com → your 4 repos (`frontend`, `product-service`, `order-service`, `user-service`).
- [ ] **S7. DockerHub tags** — open one repo → Tags tab showing the build-number tag + `latest`.
- [ ] **S8. Local images** — terminal: `docker images | grep <your-dockerhub-user>`

## Stage 5 — Functional Testing [6]
- [ ] **S9. Selenium results in Jenkins** — Stage 5 console / test report: 7 functional tests passed.
- [ ] **S10. App homepage** — browser at the frontend URL showing ShopMicro product list.
- [ ] **S11. Order confirmation** — place an order in the browser, screenshot "Order Confirmed" page.

## Stage 6 — Kubernetes [15]
- [ ] **S12. Cluster resources** — `kubectl -n shopmicro get pods,svc,hpa,pv,pvc` (all Running, PV/PVC Bound).
- [ ] **S13. Services reachable** — `minikube service list -n shopmicro` + frontend open in browser via NodePort URL.
- [ ] **S14. HPA before load** — `kubectl -n shopmicro get hpa` (2 replicas, low CPU %).
- [ ] **S15. HPA during load** — run `./scripts/demo-hpa.sh`; screenshot `kubectl get hpa` showing CPU above 50% and replicas scaled up (e.g. 2 → 5+), plus `kubectl top pods`.
- [ ] **S16. HPA after load** — replicas scaled back down towards 2.
- [ ] **S17. Fault recovery** — run `./scripts/demo-fault-recovery.sh`; screenshot showing pod deleted, replacement pod Running, health checks HTTP 200 throughout.
- [ ] **S18. Rolling update** — run `./scripts/demo-rolling-update.sh`; screenshot rollout history + `/version` changing 1.0.0 → 2.0.0 with HTTP 200s during rollout.

## Stage 7 — Prometheus / Grafana [12]
- [ ] **S19. Prometheus targets** — Prometheus UI → Status → Targets: shopmicro pods UP.
- [ ] **S20. Prometheus query** — e.g. `rate(http_requests_total[1m])` graph with data.
- [ ] **S21. Grafana datasource** — Grafana → Connections → Data sources → Prometheus "working" (or it is auto-provisioned: show it listed).
- [ ] **S22. Grafana dashboard (idle)** — ShopMicro dashboard, all 8 panels.
- [ ] **S23. Grafana dashboard (under load)** — same dashboard during `demo-hpa.sh`: CPU, request rate, replicas rising.
- [ ] **S24. Load test output** — terminal running `python3 load/load_test.py --url <frontend-url> --levels 10,50,100 --duration 30` (or Locust UI charts).

## Stage 8 — Cleanup [3]
- [ ] **S25. Cleanup run** — Jenkins build with `RUN_CLEANUP=true` Stage 8 console, or terminal `./scripts/cleanup.sh` output.
- [ ] **S26. Resources gone** — `kubectl get all -n shopmicro` (namespace deleted) + `docker images` (app images removed).

## Bonus (impresses examiners)
- [ ] **S27. Jenkins Stage View** — the full 8-stage pipeline graph, all green.
- [ ] **S28. Blue Ocean / pipeline graph** if installed.
- [ ] **S29. `kubectl describe hpa frontend-hpa`** — scaling events history.
