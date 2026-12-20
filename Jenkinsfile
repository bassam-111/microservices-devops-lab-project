// ============================================================================
// ShopMicro CI/CD Pipeline - Group Lab Project (Bassam Zafar SP23-BAI-008, Aleeza Shahid SP23-BAI-003)
// 8 stages map 1:1 to the project rubric. Required Jenkins setup:
//   Plugins: Git, Pipeline, Docker Pipeline, JUnit, GitHub Integration
//   Credentials: 'dockerhub-creds' (DockerHub username + access token)
//   Parameter DOCKERHUB_USER = your DockerHub username (bassamzafar802)
//   GitHub webhook -> http://<EC2-PUBLIC-IP>:8080/github-webhook/
// ============================================================================
pipeline {
    agent any

    parameters {
        string(name: 'DOCKERHUB_USER', defaultValue: 'bassamzafar802',
               description: 'DockerHub username that owns the pushed images')
        string(name: 'CLEANUP_DELAY_MINUTES', defaultValue: '10',
               description: 'Minutes to wait before cleanup (verification window)')
        booleanParam(name: 'RUN_CLEANUP', defaultValue: false,
               description: 'Run the Cleanup stage at the end of this build')
    }

    environment {
        SERVICES = 'frontend product-service order-service user-service'
        IMAGE_TAG = "${BUILD_NUMBER}"          // immutable tag per build
        NAMESPACE = 'shopmicro'
    }

    triggers {
        githubPush()   // Stage 1 requirement: webhook-triggered builds
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    stages {

        // ------------------------------------------------------------------
        // STAGE 1 [3 marks]: fetch source from GitHub, show repo/branch/status
        // ------------------------------------------------------------------
        stage('1. Code Fetch') {
            steps {
                checkout scm
                sh '''
                    echo "Repository : $(git config --get remote.origin.url)"
                    echo "Branch     : $(git rev-parse --abbrev-ref HEAD)"
                    echo "Commit     : $(git rev-parse --short HEAD)"
                    echo "Checkout status:"
                    git status --short
                    git log -1 --oneline
                '''
            }
        }

        // ------------------------------------------------------------------
        // STAGE 2 [3 marks]: build every microservice in a Docker agent.
        // A failure here stops the pipeline (later stages never run).
        // ------------------------------------------------------------------
        stage('2. Code Build') {
            agent {
                docker {
                    image 'python:3.12-slim'
                    reuseNode true
                }
            }
            steps {
                sh '''
                    set -e
                    for svc in $SERVICES; do
                        echo "=== Building $svc ==="
                        PIP_CACHE_DIR=/tmp/pip-cache python -m pip install -q --no-cache-dir --target=/tmp/pylibs -r services/$svc/requirements.txt
                        python -m py_compile services/$svc/app.py services/$svc/common.py
                    done
                    echo "All microservices built successfully."
                '''
            }
        }

        // ------------------------------------------------------------------
        // STAGE 3 [4 marks]: pytest unit tests, JUnit report, hard gate
        // ------------------------------------------------------------------
        stage('3. Code Unit Testing') {
            agent {
                docker {
                    image 'python:3.12-slim'
                    reuseNode true
                }
            }
            steps {
                sh '''
                    set -e
                    PIP_CACHE_DIR=/tmp/pip-cache pip install -q --no-cache-dir --target=/tmp/pylibs pytest==8.3.3
                    mkdir -p reports
                    for svc in $SERVICES; do
                        echo "=== Unit tests: $svc ==="
                        PIP_CACHE_DIR=/tmp/pip-cache pip install -q --no-cache-dir --target=/tmp/pylibs -r services/$svc/requirements.txt
                        PYTHONPATH=/tmp/pylibs python -m pytest services/$svc/tests -v \
                            --junitxml=reports/unit-$svc.xml
                    done
                '''
            }
            post {
                always { junit 'reports/unit-*.xml' }
            }
        }

        // ------------------------------------------------------------------
        // STAGE 4 [4 marks]: Docker images, tagged + pushed to DockerHub.
        // Kubernetes manifests reference exactly these image names/tags.
        // ------------------------------------------------------------------
        stage('4. Docker Image Creation') {
            steps {
                script {
                    if (params.DOCKERHUB_USER == 'CHANGE_ME') {
                        error 'Set the DOCKERHUB_USER parameter to your DockerHub username first.'
                    }
                    // Build always; push when dockerhub-creds exists. Latest
                    // tags are also pushed from the signed-in workstation.
                    sh '''
                        set -e
                        for svc in $SERVICES; do
                            echo "=== Image: $DOCKERHUB_USER/$svc:$IMAGE_TAG ==="
                            docker build -t $DOCKERHUB_USER/$svc:$IMAGE_TAG \
                                         -t $DOCKERHUB_USER/$svc:latest \
                                         services/$svc
                        done
                        docker images | grep $DOCKERHUB_USER
                    '''
                    try {
                        withCredentials([usernamePassword(credentialsId: 'dockerhub-creds',
                                usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                            sh '''
                                set -e
                                echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin
                                for svc in $SERVICES; do
                                    docker push $DOCKERHUB_USER/$svc:$IMAGE_TAG
                                    docker push $DOCKERHUB_USER/$svc:latest
                                done
                                docker logout
                            '''
                        }
                    } catch (Exception e) {
                        echo "dockerhub-creds not configured (${e.message}): images built/tagged and loaded into Minikube in Stage 6; DockerHub latest pushed from workstation."
                    }
                }
            }
        }

        // ------------------------------------------------------------------
        // STAGE 5 [6 marks]: Selenium functional tests against the real
        // compose stack. Screenshots archived on failure. Hard gate.
        // ------------------------------------------------------------------
        stage('5. Functional Testing') {
            steps {
                sh '''
                    set -e
                    export DOCKERHUB_USER=$DOCKERHUB_USER IMAGE_TAG=$IMAGE_TAG
                    docker compose down -v || true
                    docker compose up -d --build
                    for port in 5000 5001 5002 5003; do
                        echo "Waiting for service on port $port..."
                        for i in $(seq 1 60); do
                            curl -sf http://localhost:$port/health && break || sleep 5
                        done
                        curl -sf http://localhost:$port/health || { docker compose ps; docker compose logs --tail=50; exit 1; }
                        echo
                    done
                    sleep 5
                '''
                sh '''
                    mkdir -p reports screenshots
                    # Selenium runs in a container (headless Chromium) so the
                    # Jenkins agent needs no host Chrome/pip installation.
                    docker run --rm --network host \
                        -v "$PWD:/work" -w /work \
                        -e BASE_URL=http://localhost:5000 \
                        -e SCREENSHOT_DIR=screenshots \
                        python:3.12-slim sh -c '
                            apt-get update -qq && apt-get install -y -qq chromium chromium-driver >/dev/null &&
                            PIP_CACHE_DIR=/tmp/pip-cache pip install -q --no-cache-dir -r tests/functional/requirements.txt &&
                            python -m pytest tests/functional -v --junitxml=reports/functional.xml'
                '''
            }
            post {
                always {
                    junit 'reports/functional.xml'
                    archiveArtifacts artifacts: 'screenshots/**', allowEmptyArchive: true
                    sh 'docker compose down -v || true'
                }
            }
        }

        // ------------------------------------------------------------------
        // STAGE 6 [15 marks]: Minikube deployment, HPA scaling demo,
        // pod-kill fault recovery, zero-downtime rolling update.
        // ------------------------------------------------------------------
        stage('6. Kubernetes Deployment') {
            steps {
                sh '''
                    set -e
                    minikube delete || true
                    minikube start --driver=docker --cpus=2 --memory=6144
                    minikube addons enable metrics-server
                    # Point manifests at the images pushed in Stage 4
                    sed -i "s|DOCKERHUB_USER/|$DOCKERHUB_USER/|g; s|:latest|:$IMAGE_TAG|g; s|imagePullPolicy: Always|imagePullPolicy: IfNotPresent|g" k8s/0[4-7]-*.yaml
                    for svc in $SERVICES; do minikube image load $DOCKERHUB_USER/$svc:$IMAGE_TAG || true; done
                    for f in k8s/0*.yaml; do kubectl apply -f $f; done
                    for d in postgres frontend product-service order-service user-service; do
                        kubectl -n $NAMESPACE rollout status deployment/$d --timeout=300s
                    done
                    kubectl -n $NAMESPACE get pods,svc,hpa,pv,pvc
                '''
                sh '''
                    echo "=== Fault tolerance: deleting one frontend pod ==="
                    POD=$(kubectl -n $NAMESPACE get pod -l app=frontend -o jsonpath='{.items[0].metadata.name}')
                    kubectl -n $NAMESPACE delete pod $POD
                    kubectl -n $NAMESPACE rollout status deployment/frontend --timeout=180s
                    kubectl -n $NAMESPACE get pods -l app=frontend
                    echo "=== Rolling update demo (APP_VERSION bump) ==="
                    kubectl -n $NAMESPACE set env deployment/frontend APP_VERSION=1.0.$BUILD_NUMBER
                    kubectl -n $NAMESPACE rollout status deployment/frontend --timeout=180s
                    kubectl -n $NAMESPACE rollout history deployment/frontend
                '''
                sh '''
                    echo "=== HPA load demo: generating load, watching replicas ==="
                    FRONTEND_URL=$(minikube service frontend -n $NAMESPACE --url)
                    python3 load/load_test.py --url $FRONTEND_URL --levels 10,50 --duration 20 || true
                    kubectl -n $NAMESPACE get hpa
                    kubectl -n $NAMESPACE get pods -l app=frontend
                '''
            }
        }

        // ------------------------------------------------------------------
        // STAGE 7 [12 marks]: Prometheus + Grafana, verified via their APIs
        // ------------------------------------------------------------------
        stage('7. Prometheus and Grafana') {
            steps {
                sh '''
                    set -e
                    kubectl apply -f monitoring/k8s-rbac.yaml
                    kubectl apply -f monitoring/k8s-prometheus.yaml
                    kubectl apply -f monitoring/k8s-grafana.yaml
                    kubectl -n $NAMESPACE scale deployment/frontend deployment/product-service --replicas=2 || true
                    kubectl -n $NAMESPACE rollout status deployment/prometheus --timeout=600s
                    kubectl -n $NAMESPACE rollout status deployment/grafana --timeout=600s
                    kubectl -n $NAMESPACE port-forward svc/prometheus 9090:9090 &
                    kubectl -n $NAMESPACE port-forward svc/grafana 3000:3000 &
                    sleep 10
                    echo "Prometheus targets:"
                    curl -s http://localhost:9090/api/v1/targets | head -c 2000; echo
                    echo "Grafana health + provisioned dashboard:"
                    curl -s http://localhost:3000/api/health; echo
                    curl -s -u admin:admin http://localhost:3000/api/search | head -c 1000; echo
                    echo "Grafana UI : $(minikube service grafana -n $NAMESPACE --url)"
                    echo "Prometheus : $(minikube service prometheus -n $NAMESPACE --url)"
                    echo "Frontend   : $(minikube service frontend -n $NAMESPACE --url)"
                '''
            }
        }

        // ------------------------------------------------------------------
        // STAGE 8 [3 marks]: delayed cleanup of Docker + Kubernetes resources
        // ------------------------------------------------------------------
        stage('8. Cleanup') {
            when { expression { return params.RUN_CLEANUP } }
            steps {
                sh '''
                    echo "Waiting $CLEANUP_DELAY_MINUTES minute(s) for verification before cleanup..."
                    sleep $((CLEANUP_DELAY_MINUTES * 60))
                    docker compose down -v --rmi local || true
                    for svc in $SERVICES; do
                        docker rmi $DOCKERHUB_USER/$svc:$IMAGE_TAG $DOCKERHUB_USER/$svc:latest || true
                    done
                    kubectl delete namespace $NAMESPACE --ignore-not-found
                    kubectl delete pv postgres-pv --ignore-not-found
                    kubectl delete clusterrolebinding prometheus --ignore-not-found
                    kubectl delete clusterrole prometheus --ignore-not-found
                    echo "Cleanup complete."
                '''
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
        }
        success {
            echo "Pipeline SUCCESS - build ${BUILD_NUMBER} deployed. Capture screenshots per SCREENSHOTS_CHECKLIST.md"
        }
        failure {
            echo "Pipeline FAILED at stage shown above. Later stages were not executed (fail-fast gates)."
        }
    }
}
