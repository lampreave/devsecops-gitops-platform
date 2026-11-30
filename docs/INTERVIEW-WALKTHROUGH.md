# 5-Minute Interview Walkthrough Guide

Use this structured playbook when presenting the repository live during a Senior DevOps, DevSecOps, or Platform Engineering interview.

---

## Pre-Interview 30-Second Setup

Before joining the call, open 3 browser tabs and 1 terminal:

1. **Tab 1:** Repository `README.md` (shows the Hero Banner, Architecture SVG, and Defense-in-Depth diagram).
2. **Tab 2:** Latest green run in **GitHub Actions** (shows parallel reusable workflows + the Markdown **Job Summary** table) and **Security → Code scanning** (Trivy SARIF + OpenSSF Scorecard).
3. **Tab 3 (optional live demo):** Run `make docker-run` (or `make run-local`) and open `http://127.0.0.1:8080/ui` to show the live dark-mode **Status Dashboard**.

---

## Live Demo Script (5 Minutes)

### 0:00 – 1:00 · Big Picture & Platform Philosophy
- Show the **Architecture** and **Defense-in-Depth** diagrams in `README.md`.
- **Key framing:** *"I built this as a $0-cost, fully reproducible reference platform to demonstrate how I connect shift-left security, supply chain integrity, GitOps delivery, and SRE operations into one cohesive workflow—without over-engineering."*

### 1:00 – 2:30 · Reusable CI/CD & Supply Chain Security
- Open `.github/workflows/platform-pipeline.yml` and `.github/workflows/reusable-devsecops-ci.yml`.
- Highlight:
  - **Parameterized `workflow_call` templates** (how platform teams scale standards across dozens of microservices).
  - **Branch-policy CVE gating** (`ignore-unfixed: true` + blocking on `main`, advisory option for experimental branches — reference **ADR-001**).
  - **Zero-key Supply Chain:** Syft CycloneDX SBOM + Trivy SARIF → GitHub Security tab + **Cosign keyless OIDC signing** + **SLSA build provenance**.
  - **Executive Job Summary:** Show the rendered Markdown table on a workflow run.

### 2:30 – 3:45 · Policy-as-Code, GitOps & Progressive Delivery
- Open `policies/kyverno/admission/` and `policies/kyverno/supply-chain/verify-image-signature.yaml`.
  - Explain how `kyverno test` and `kyverno apply` validate rendered Helm manifests in CI *and* enforce the same rules at cluster admission time (**ADR-004**).
- Open `gitops/argocd/applicationset-envs.yaml` and `gitops/progressive-delivery/rollout-canary.yaml`.
  - Contrast `dev` (auto-sync + prune + selfHeal) vs `prod` (controlled promotion + Prometheus-gated Argo Rollouts canary `20% → 50% → 100%`).

### 3:45 – 5:00 · Hardened Runtime, IaC & SRE Operations
- Show the live **Status Dashboard** (`http://127.0.0.1:8080/ui`) or run `make test` in terminal.
  - Point out: **0 external runtime dependencies**, non-root `UID 10001`, read-only rootfs detection, strict **SHA-256 CSP** (no `'unsafe-inline'`), graceful `SIGTERM` draining, and `/metrics`.
- Briefly mention `infra/terraform/modules/github-oidc-ecr/` (keyless AWS OIDC, **ADR-003**), `infra/ansible/linux-hardening.yml`, and `observability/prometheus-alerts.yaml` linked directly to `docs/runbooks/`.

---

## Common Senior Interview Follow-Ups & Ready Answers

| Interviewer Question | Where to Point | Talking Point |
|---|---|---|
| *"How do you avoid developer friction with security gates?"* | `docs/adr/001-blocking-vs-advisory-security-gates.md` | Separate deterministic always-blocking checks (secrets, lint, schema) from CVE gates filtered to `ignore-unfixed: true` so builds don't break on unpatchable upstream packages. |
| *"Why ArgoCD pull model instead of `helm upgrade` in GitHub Actions?"* | `docs/adr/002-gitops-pull-model-with-argocd.md` | Eliminates cluster-admin kubeconfig secrets in CI, provides continuous drift detection (`selfHeal`), and gives auditable Git-backed rollbacks. |
| *"How do you secure CI-to-cloud authentication?"* | `docs/adr/003-oidc-keyless-cloud-auth.md` & `infra/terraform/` | Short-lived OIDC federation scoped strictly to `repo` + `ref`, zero static IAM access keys, KMS-encrypted immutable ECR. |
| *"What stops someone from bypassing CI and deploying an insecure pod?"* | `policies/kyverno/` & `docs/adr/004-supply-chain-attestation-and-admission-control.md` | Defense-in-depth: Kyverno enforces the same hardening + Cosign signature verification at Kubernetes admission time. |
| *"How do you handle a bad production release?"* | `gitops/progressive-delivery/` & `docs/runbooks/argocd-rollback.md` | Automated Prometheus SLO canary abort (`< 99%` success rate) plus documented Git revert / ArgoCD rollback runbook linked directly inside `PrometheusRule` alerts. |
| *"Why zero external Python dependencies in `demo-service`?"* | `app/src/server.py` & `app/Dockerfile` | Minimizes transitive CVE noise so Trivy stays clean and highlights container hardening (`UID 10001`, `--read-only`, `drop: ALL`, SHA-256 CSP) without framework bloat. |
