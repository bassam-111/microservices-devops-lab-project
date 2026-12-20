#!/usr/bin/env bash
# One-time setup on a fresh Ubuntu 22.04/24.04 EC2 instance (t3.large or bigger
# recommended: Jenkins + Minikube + 4 services + monitoring need ~4 GB RAM).
# Installs: Docker, Jenkins (+Java 17), kubectl, Minikube, Python, Chrome.
set -euo pipefail
sudo apt-get update -y
sudo apt-get install -y ca-certificates curl gnupg git python3 python3-pip unzip

echo "=== Docker ==="
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update -y
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker "$USER"
sudo usermod -aG docker jenkins || true
sudo systemctl enable --now docker

echo "=== Java 17 + Jenkins ==="
sudo apt-get install -y fontconfig openjdk-17-jre
curl -fsSL https://pkg.jenkins.io/debian-stable/jenkins.io-2023.key | sudo tee /usr/share/keyrings/jenkins-keyring.asc > /dev/null
echo "deb [signed-by=/usr/share/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" \
  | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
sudo apt-get update -y
sudo apt-get install -y jenkins
sudo usermod -aG docker jenkins
sudo systemctl enable --now jenkins
sudo systemctl restart jenkins

echo "=== kubectl ==="
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl && rm kubectl

echo "=== Minikube ==="
curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64
sudo install minikube-linux-amd64 /usr/local/bin/minikube && rm minikube-linux-amd64

echo "=== Google Chrome (Selenium headless) ==="
curl -LO https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb
sudo apt-get install -y ./google-chrome-stable_current_amd64.deb || sudo apt-get -f install -y
rm -f google-chrome-stable_current_amd64.deb

echo
echo "DONE. Next steps:"
echo " 1. Log out/in (docker group), then: minikube start --driver=docker --cpus=2 --memory=4096"
echo " 2. Jenkins: http://<EC2-PUBLIC-IP>:8080  initial password:"
sudo cat /var/lib/jenkins/secrets/initialAdminPassword || true
echo " 3. Open EC2 security-group ports: 8080 (Jenkins), 5000, 3000, 9090, 30080, 30300, 30090"
