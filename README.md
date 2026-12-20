# ShopMicro — Automated, Scalable & Resilient Microservices Deployment and Monitoring System

**Group Lab Project · Bassam Zafar (SP23-BAI-008) & Aleeza Shahid (SP23-BAI-003) · COMSATS University Islamabad (BS AI)**

A complete DevOps implementation: 4 interdependent microservices + PostgreSQL,
built/tested/containerised by a Jenkins CI/CD pipeline (GitHub webhook →
unit tests → DockerHub → Selenium functional tests), deployed to Kubernetes
(Minikube) with HPA autoscaling, fault recovery and zero-downtime rolling
updates, and monitored with Prometheus + Grafana.

> **GitHub:** https://github.com/bassam-111/microservices-devops-lab-project ·
> **DockerHub:** https://hub.docker.com/u/bassamzafar802 (images: `bassamzafar802/frontend`, `/product-service`, `/order-service`, `/user-service`) ·
> **Report:** `Zafar_SP23-BAI-008_LabProject_Report.pdf` ·
> **Screenshot guide:** `SCREENSHOTS_CHECKLIST.md` ·
> **Real local evidence:** `evidence/`

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|git push| GH[GitHub Repo]
    GH -->|webhook| J[Jenkins on EC2]
    J -->|build + unit test| J
    J -->|push images| DH[DockerHub]
    J -->|Selenium tests| DC[Docker Compose stack]
    J -->|kubectl apply| K8s
    subgraph K8s[Kubernetes / Minikube - namespace shopmicro]
        FE[frontend :5000<br/>NodePort 30080, HPA 2-10]
        PS[product-service :5001<br/>HPA 2-10]
        OS[order-service :5002]
        US[user-service :5003]
        DB[(PostgreSQL :5432<br/>PV + PVC 1Gi)]
        PROM[Prometheus :9090]
        GRAF[Grafana :3000]
        FE --> PS
        FE --> OS
        FE --> US
        OS -->|reserve stock| PS
        OS -->|validate user| US
        PS --> DB
        OS --> DB
        US --> DB
        PROM -->|scrape /metrics| FE & PS & OS & US
        GRAF --> PROM
    end
    DH -->|pull images| K8s
    User[User / Browser] --> FE
```

```
User ──> frontend ──> product-service ──┐
              │  └──> order-service ────┼──> PostgreSQL (PV/PVC)
              └─────> user-service ─────┘
order-service ──> product-service (atomic stock reserve)
order-service ──> user-service    (customer validation)
Prometheus ──scrapes /metrics──> all services ──> Grafana dashboards
GitHub ──webhook──> Jenkins ──> DockerHub ──> Kubernetes (Minikube)
```

| Service | Port | Responsibility | Data |
|---|---|---|---|
| frontend | 5000 | Web UI: browse/search/add products, place orders, health page | — |
| product-service | 5001 | Catalogue, search, atomic stock reservation | `products` |
| order-service | 5002 | Orders; validates user + reserves stock via other services | `orders` |
| user-service | 5003 | Customer accounts | `users` |
| postgres | 5432 | Persistent storage (PV/PVC in K8s, volume in Compose) | all tables |

Every service exposes `/health` (liveness), `/ready` (readiness incl. DB check),
`/version` (rolling-update proof) and `/metrics` (Prometheus: request count,
5xx errors, latency histogram). Structured JSON logs, env-based config,
graceful 502/503 handling when a downstream service is down.

## Rubric → evidence map

| # | Rubric stage | Marks | Where it lives | Evidence |
|---|---|---|---|---|
| 1 | Code Fetch | 3 | `Jenkinsfile` stage 1, `githubPush()` trigger | S1–S3 |
| 2 | Code Build | 3 | Stage 2, Docker agent `python:3.12-slim`, fail-fast | S4 |
| 3 | Unit Testing | 4 | Stage 3, `services/*/tests/` (24 tests), JUnit publish | S5, `evidence/unit-tests.txt` |
| 4 | Docker Images | 4 | Stage 4, `services/*/Dockerfile`, tag = build no. + latest | S6–S8 |
| 5 | Functional Testing | 6 | Stage 5, `tests/functional/` Selenium (7 tests), failure screenshots | S9–S11 |
| 6 | Kubernetes | 15 | Stage 6, `k8s/` (Deploy/Svc/PV/PVC/HPA), `scripts/demo-*.sh` | S12–S18 |
| 7 | Prometheus/Grafana | 12 | Stage 7, `monitoring/`, provisioned 8-panel dashboard, `load/` | S19–S24 |
| 8 | Cleanup | 3 | Stage 8 (parameterised delay), `scripts/cleanup.sh` | S25–S26 |

## Quickstart

### A. Local (no Docker) — unit tests + run
```bash
python3 -m venv .venv && .venv/bin/pip install flask pytest requests
for s in frontend product-service order-service user-service; do
  .venv/bin/python -m pytest services/$s/tests -v   # 24 tests
done
```

### B. Docker Compose (app + PostgreSQL + Prometheus + Grafana)
```bash
cp .env.example .env        # set DOCKERHUB_USER + passwords
docker compose up --build
# Frontend http://localhost:5000 · Prometheus :9090 · Grafana :3000 (admin/admin)
python3 load/load_test.py --url http://localhost:5000 --levels 5,20,50 --duration 10
```

### C. Kubernetes (Minikube)
```bash
minikube start --driver=docker --cpus=2 --memory=4096
minikube addons enable metrics-server
DOCKERHUB_USER=<your-dockerhub-username> ./scripts/deploy-minikube.sh
./scripts/demo-hpa.sh              # autoscaling under load
./scripts/demo-fault-recovery.sh   # pod kill -> self-healing
./scripts/demo-rolling-update.sh   # zero-downtime v2 + rollback
```

### D. Full CI/CD on EC2 + Jenkins
1. Launch Ubuntu EC2 (t3.large+, open ports 22/8080/5000/3000/9090/30080/30300/30090).
2. `./scripts/setup-ec2.sh` — installs Docker, Jenkins, kubectl, Minikube, Chrome.
3. Push this repo to GitHub; add webhook `http://<EC2-IP>:8080/github-webhook/`.
4. Jenkins: install Git/Pipeline/Docker Pipeline/JUnit/GitHub plugins;
   add credential `dockerhub-creds`; create Pipeline job from SCM (this repo);
   set parameter `DOCKERHUB_USER`. Push a commit → watch all 8 stages run.
5. Capture screenshots per `SCREENSHOTS_CHECKLIST.md`.

## Measured local performance (real, `evidence/load-test-local.txt`)

Single frontend instance, Flask dev server, SQLite, one host, 10 s/level:

| Concurrent users | Requests | Errors | Req/s | Mean | p95 | p99 |
|---|---|---|---|---|---|---|
| 5 | 1,884 | 0 | 188.4 | 26.6 ms | 42.3 ms | 59.4 ms |
| 20 | 1,801 | 0 | 180.1 | 111.6 ms | 169.8 ms | 203.6 ms |
| 50 | 1,766 | 0 | 176.6 | 283.7 ms | 447.2 ms | 520.1 ms |

Throughput saturates at ~180 req/s on one replica while p95 latency grows
10× — exactly the bottleneck the HPA removes by adding replicas (Stage 6/7
experiment). Zero errors at every level: graceful degradation, not failure.

## Viva Q&A (likely questions, crisp answers)

- **Why microservices?** Independent deploy/scale/failure isolation per
  capability; here product reads scale via HPA without scaling orders.
- **How does the webhook trigger Jenkins?** GitHub POSTs to
  `/github-webhook/` on push; the `githubPush()` trigger starts the job,
  Stage 1 checks out that exact commit.
- **How do you stop a bad build deploying?** Fail-fast gates: unit tests
  (Stage 3) and Selenium tests (Stage 5) must pass; a failed stage stops the
  pipeline, so no image is pushed/deployed from broken code.
- **Why tag images with the build number?** Immutable, traceable releases;
  Kubernetes pulls exactly the tested image and rollback = previous tag.
- **Deployment vs Pod?** A Deployment declares desired replicas/state; it
  creates ReplicaSets/Pods and replaces failed pods automatically.
- **Service types?** ClusterIP = internal only (backend services, DB);
  NodePort exposes the frontend/Grafana/Prometheus outside the cluster.
- **PV vs PVC?** PV = actual storage resource; PVC = a claim/request that
  binds to it. PostgreSQL data survives pod restarts via the PVC.
- **How does HPA decide?** metrics-server feeds CPU usage; HPA keeps average
  CPU ≈ 50% of the 100m request by adjusting replicas between 2 and 10.
- **Why resource requests/limits?** Requests drive scheduling + HPA maths;
  limits cap noisy neighbours. Without requests HPA cannot compute %.
- **Rolling update vs recreate?** Rolling (`maxSurge=1, maxUnavailable=0`)
  keeps full capacity during upgrade; Recreate (used for PostgreSQL) stops
  the old pod first — correct for a single-writer volume.
- **Liveness vs readiness probe?** Liveness restarts a hung container;
  readiness removes a not-yet-ready pod from Service endpoints.
- **How does Prometheus find pods?** Kubernetes service discovery + the
  `prometheus.io/scrape` annotations on each pod template; RBAC grants
  get/list/watch on pods/services/endpoints.
- **What does Grafana add?** Visualisation/alerting over Prometheus data;
  datasource + dashboard here are provisioned as code (ConfigMaps).
- **What happens if product-service dies mid-order?** Order-service returns
  503, no partial order is written, stock is untouched (reserve is atomic);
  Kubernetes restarts the pod and the Service reroutes to healthy replicas.
- **Secrets handling?** DB password via K8s Secret / Jenkins credentials,
  never hard-coded in images; the committed secret is a labelled lab example.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| HPA shows `<unknown>/50%` | metrics-server not ready | `minikube addons enable metrics-server`, wait 1–2 min |
| Pod `ImagePullBackOff` | Wrong `DOCKERHUB_USER`/tag, or image not pushed | Check Stage 4 push + `kubectl describe pod` |
| Pod `CrashLoopBackOff` | DB not ready / bad `DATABASE_URL` | `kubectl logs`, check Secret + postgres readiness |
| PVC `Pending` | PV missing/mismatched class | Apply `k8s/03-postgres.yaml`, check `storageClassName: manual` |
| Jenkins can't run docker | jenkins user not in docker group | `sudo usermod -aG docker jenkins && sudo systemctl restart jenkins` |
| Webhook not firing | EC2 port 8080 closed / wrong URL | Security group + payload URL ends `/github-webhook/` |
| Selenium can't start Chrome | No Chrome/driver on agent | Run `scripts/setup-ec2.sh`; headless flags already set |
| Grafana panels empty | Prometheus targets down / no traffic yet | Check S19 targets, generate load, widen time range |

## Project layout

```
services/            4 microservices (app.py, common.py, Dockerfile, tests/)
tests/functional/    Selenium end-to-end suite (screenshot on failure)
load/                Locust file + stdlib load generator
k8s/                 Namespace, ConfigMap, Secret, PV/PVC, Deployments,
                     Services, HPAs, NetworkPolicy, kustomization
monitoring/          Prometheus + Grafana (Compose + Kubernetes, RBAC,
                     provisioned datasource & 8-panel dashboard)
scripts/             EC2 setup, deploy, HPA/fault/rolling demos, cleanup
evidence/            Real local test/load/YAML-validation output
Jenkinsfile          8-stage declarative pipeline (= 8 rubric stages)
docker-compose.yml   Full local stack
```
