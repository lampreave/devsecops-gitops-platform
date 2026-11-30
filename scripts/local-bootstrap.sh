#!/usr/bin/env bash
set -euo pipefail

CLUSTER_NAME="${CLUSTER_NAME:-devsecops-demo}"
IMAGE_TAG="${IMAGE_TAG:-ghcr.io/lampreave/devsecops-gitops-platform/demo-service:1.0.0}"
WITH_OBSERVABILITY=false
WITH_KYVERNO=false

for arg in "$@"; do
  case "${arg}" in
    --with-observability) WITH_OBSERVABILITY=true ;;
    --with-kyverno)       WITH_KYVERNO=true ;;
    -h|--help)
      echo "Usage: $0 [--with-kyverno] [--with-observability]"
      echo "  --with-kyverno        Install Kyverno and apply admission ClusterPolicies"
      echo "  --with-observability  Install kube-prometheus-stack (Prometheus + Grafana) & SLO alerts"
      exit 0
      ;;
    *)
      echo "Unknown option: ${arg}" >&2
      exit 1
      ;;
  esac
done

for cmd in docker kind kubectl helm; do
  if ! command -v "${cmd}" >/dev/null 2>&1; then
    echo "Error: required tool '${cmd}' is not installed." >&2
    exit 1
  fi
done

echo "==> 1. Building demo-service container image locally..."
docker build -t "${IMAGE_TAG}" -f app/Dockerfile app

echo "==> 2. Creating kind cluster '${CLUSTER_NAME}' (if not present)..."
if ! kind get clusters | grep -qx "${CLUSTER_NAME}"; then
  kind create cluster --name "${CLUSTER_NAME}"
fi

echo "==> 3. Loading local image into kind cluster..."
kind load docker-image "${IMAGE_TAG}" --name "${CLUSTER_NAME}"

if [ "${WITH_KYVERNO}" = "true" ]; then
  echo "==> 4a. Installing Kyverno Admission Controller & platform ClusterPolicies..."
  helm repo add kyverno https://kyverno.github.io/kyverno/ >/dev/null 2>&1 || true
  helm repo update kyverno >/dev/null
  helm upgrade --install kyverno kyverno/kyverno \
    --namespace kyverno --create-namespace \
    --set admissionController.replicas=1 \
    --set backgroundController.replicas=1 \
    --set cleanupController.replicas=1 \
    --set reportsController.replicas=1 \
    --wait
  kubectl apply -f policies/kyverno/admission/
fi

if [ "${WITH_OBSERVABILITY}" = "true" ]; then
  echo "==> 4b. Installing Prometheus & Grafana (kube-prometheus-stack)..."
  helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null 2>&1 || true
  helm repo update prometheus-community >/dev/null
  helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
    --namespace monitoring --create-namespace \
    --set alertmanager.enabled=false \
    --set grafana.defaultDashboardsEnabled=false \
    --wait
  kubectl create namespace demo-prod --dry-run=client -o yaml | kubectl apply -f -
  kubectl apply -f observability/prometheus-alerts.yaml
fi

echo "==> 5. Installing ArgoCD..."
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl wait --for=condition=available deployment/argocd-server -n argocd --timeout=180s

echo "==> 6. Applying ArgoCD AppProject & Root App-of-Apps..."
kubectl apply -f gitops/argocd/projects/platform-project.yaml
kubectl apply -f gitops/argocd/root-app.yaml

cat <<EOF

========================================================================
 Local DevSecOps & GitOps Platform is Ready!
========================================================================

 1) ArgoCD UI:
    kubectl port-forward svc/argocd-server -n argocd 8443:443
    URL:      https://localhost:8443  (user: admin)
    Password: kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d; echo

 2) Demo Service Status Dashboard (once synced):
    kubectl port-forward svc/demo-service-dev -n demo-dev 8080:80
    URL:      http://localhost:8080/ui

 3) Live Traffic Generator (for metrics/Grafana demos):
    make demo-traffic
EOF

if [ "${WITH_OBSERVABILITY}" = "true" ]; then
  cat <<EOF

 4) Grafana UI:
    kubectl port-forward svc/kube-prometheus-stack-grafana -n monitoring 3000:80
    URL:      http://localhost:3000  (import observability/grafana-dashboard.json)
EOF
fi
