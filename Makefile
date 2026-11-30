SHELL := /usr/bin/env bash
.DEFAULT_GOAL := help

CLUSTER_NAME ?= devsecops-demo
IMAGE_NAME   ?= demo-service:local
CHART_PATH   ?= charts/demo-service
PORT         ?= 8080
TARGET_URL   ?= http://127.0.0.1:$(PORT)

.PHONY: help test lint run-local docker-build docker-run helm-check yaml-check kyverno-test verify-all up up-obs demo-traffic down

help: ## Show available platform commands
	@printf "\033[1;36mDevSecOps & GitOps Reference Platform\033[0m\n"
	@printf "Usage: make <target>\n\n"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[32m%-16s\033[0m %s\n", $$1, $$2}'

test: ## Run unit, API, and security-header contract tests
	PYTHONPATH=app pytest -v app/tests

lint: ## Run Ruff static analysis (if installed)
	@command -v ruff >/dev/null 2>&1 || { echo "ruff not installed (pip install -r app/requirements-dev.txt)"; exit 1; }
	ruff check app

run-local: ## Start demo-service locally on http://127.0.0.1:$(PORT)/ui
	@echo "==> Starting demo-service on http://127.0.0.1:$(PORT) (open /ui in your browser)"
	APP_PORT=$(PORT) PYTHONPATH=app python3 -m src.server

docker-build: ## Build hardened multi-stage container image locally
	docker build -t $(IMAGE_NAME) -f app/Dockerfile app

docker-run: docker-build ## Run container with read-only rootfs and dropped capabilities (override with PORT=8081)
	@echo "==> Open http://127.0.0.1:$(PORT)/ui in your browser (Ctrl+C to stop)"
	docker run --rm -p $(PORT):8080 \
		--read-only \
		--cap-drop=ALL \
		--security-opt=no-new-privileges:true \
		$(IMAGE_NAME)

helm-check: ## Lint and render Helm chart for dev and prod overlays
	helm lint $(CHART_PATH) -f $(CHART_PATH)/values-dev.yaml
	helm lint $(CHART_PATH) -f $(CHART_PATH)/values-prod.yaml
	@mkdir -p /tmp/demo-rendered
	helm template demo-dev $(CHART_PATH) -n demo-dev -f $(CHART_PATH)/values-dev.yaml > /tmp/demo-rendered/dev.yaml
	helm template demo-prod $(CHART_PATH) -n demo-prod -f $(CHART_PATH)/values-prod.yaml > /tmp/demo-rendered/prod.yaml
	@echo "==> Rendered manifests written to /tmp/demo-rendered/{dev,prod}.yaml"
	@if command -v kubeconform >/dev/null 2>&1; then \
		kubeconform -strict -ignore-missing-schemas -summary /tmp/demo-rendered/dev.yaml /tmp/demo-rendered/prod.yaml; \
	else \
		echo "==> kubeconform not installed locally (skipped; enforced in CI)"; \
	fi

yaml-check: ## Validate YAML & JSON syntax across GitOps, policies, and observability
	python3 -c 'import glob, json, yaml; \
	files = sorted({f for p in ["gitops/**/*.yaml", "policies/**/*.yaml", "observability/*.yaml", ".github/**/*.yml"] for f in glob.glob(p, recursive=True)}); \
	assert files; \
	[list(yaml.safe_load_all(open(f))) for f in files]; \
	json.load(open("observability/grafana-dashboard.json")); \
	print(f"Validated {len(files)} YAML files and grafana-dashboard.json cleanly.")'

kyverno-test: ## Execute Kyverno policy unit tests (requires kyverno CLI)
	@command -v kyverno >/dev/null 2>&1 || { echo "kyverno CLI not installed (enforced automatically in CI)"; exit 1; }
	kyverno test policies/kyverno/tests

verify-all: test helm-check yaml-check ## Run full local verification suite
	@if command -v kyverno >/dev/null 2>&1; then \
		kyverno test policies/kyverno/tests; \
		kyverno apply policies/kyverno/admission --resource /tmp/demo-rendered/dev.yaml --resource /tmp/demo-rendered/prod.yaml --audit-warn=false; \
	else \
		echo "==> kyverno CLI not installed locally (skipped; enforced in CI)"; \
	fi
	@echo "==> All local checks passed!"

up: ## Bootstrap local kind cluster with ArgoCD
	./scripts/local-bootstrap.sh

up-obs: ## Bootstrap kind + ArgoCD + Kyverno + Prometheus/Grafana
	./scripts/local-bootstrap.sh --with-kyverno --with-observability

demo-traffic: ## Send live synthetic HTTP traffic for Grafana/metrics demos
	TARGET_URL=$(TARGET_URL) ./scripts/demo-traffic.sh

down: ## Destroy the local kind demo cluster
	kind delete cluster --name $(CLUSTER_NAME)
