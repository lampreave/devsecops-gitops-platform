<p align="center">
  <img src="docs/assets/banner.svg" alt="DevSecOps and GitOps Reference Platform" width="100%">
</p>

<p align="center">
  <a href="https://github.com/lampreave/devsecops-gitops-platform/actions/workflows/platform-pipeline.yml"><img src="https://github.com/lampreave/devsecops-gitops-platform/actions/workflows/platform-pipeline.yml/badge.svg" alt="Platform DevSecOps & GitOps Pipeline"></a>
  <a href="https://github.com/lampreave/devsecops-gitops-platform/actions/workflows/dast-owasp-zap.yml"><img src="https://github.com/lampreave/devsecops-gitops-platform/actions/workflows/dast-owasp-zap.yml/badge.svg" alt="OWASP ZAP Baseline DAST"></a>
  <a href="https://github.com/lampreave/devsecops-gitops-platform/actions/workflows/scorecard.yml"><img src="https://github.com/lampreave/devsecops-gitops-platform/actions/workflows/scorecard.yml/badge.svg" alt="OpenSSF Scorecard"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-0ea5e9.svg?style=flat" alt="License: MIT"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Kubernetes-Hardened-326ce5?style=flat-square&logo=kubernetes&logoColor=white" alt="Kubernetes">
  <img src="https://img.shields.io/badge/ArgoCD-GitOps%20%2B%20Rollouts-ef7b4d?style=flat-square&logo=argo&logoColor=white" alt="ArgoCD">
  <img src="https://img.shields.io/badge/Kyverno-Policy--as--Code-10b981?style=flat-square" alt="Kyverno">
  <img src="https://img.shields.io/badge/Sigstore-Cosign%20%2B%20SLSA-22d3ee?style=flat-square" alt="Cosign & SLSA">
  <img src="https://img.shields.io/badge/Terraform-AWS%20OIDC-7b42bc?style=flat-square&logo=terraform&logoColor=white" alt="Terraform">
  <img src="https://img.shields.io/badge/Ansible-CIS%20Hardening-ee0000?style=flat-square&logo=ansible&logoColor=white" alt="Ansible">
  <img src="https://img.shields.io/badge/Cost-%240%20Local%20Reproducible-059669?style=flat-square" alt="$0 Cloud Cost">
</p>

---

A production-style **DevSecOps, Supply Chain Security, GitOps, and Cloud Platform Engineering reference implementation** built by [Eduardo Lampreave](https://www.linkedin.com/in/eduardolampreave) (*Senior DevOps Engineer · Certified DevSecOps Professional*).

It demonstrates end-to-end secure software delivery — from developer pre-commit hooks and reusable CI/CD pipelines with **keyless Cosign + SLSA provenance**, through **Kyverno Kubernetes admission control**, **ArgoCD & Argo Rollouts canary delivery**, **keyless AWS OIDC Terraform**, **Ansible Linux hardening**, and **Prometheus/Grafana SRE observability** — engineered for **$0 cloud cost** and 100% local reproducibility.

> [!NOTE]
> **Confidentiality:** 100% of the code, manifests, policies, workflows, and documentation in this repository are original reference implementations using a synthetic demo service. No proprietary employer code, configurations, or secrets are included.

---

### Why This Platform Stands Out

| Shift-Left & Supply Chain | GitOps & Policy-as-Code | Hardened Runtime & SRE |
|---|---|---|
| Parameterized `workflow_call` pipelines, Gitleaks, Ruff, Hadolint, Syft CycloneDX SBOM, Trivy blocking gates + GitHub SARIF, **Cosign keyless OIDC**, **SLSA provenance**, and OpenSSF Scorecard. | Scoped ArgoCD `AppProject`, App-of-Apps + `ApplicationSet` (`dev`/`prod`), **Argo Rollouts** metric-gated canary delivery, and **Kyverno ClusterPolicies** tested in CI and enforced at admission. | Zero-dependency Python microservice with dark-mode **Status Dashboard UI** (strict SHA-256 CSP), `UID 10001`, read-only rootfs, default-deny `NetworkPolicy`, Prometheus SLO alerts, Grafana dashboard, ADRs, and runbooks. |

---

## System Architecture

<p align="center">
  <img src="docs/assets/architecture.svg" alt="End-to-End Platform Architecture" width="100%">
</p>

<details>
<summary>View editable Mermaid architecture diagram</summary>

```mermaid
flowchart LR
    DEV["Developer PR / pre-commit"] --> GHA["GitHub Actions (Reusable Workflows)"]
    subgraph CI["Automated DevSecOps & Supply Chain Gates"]
        GHA --> SEC1["Gitleaks + Ruff + Pytest"]
        GHA --> SEC2["Hadolint + Syft CycloneDX SBOM"]
        SEC1 & SEC2 --> BUILD["Hardened Multi-Stage Image"]
        BUILD --> TRIVY["Trivy Gate + GitHub SARIF"]
        BUILD --> ZAP["OWASP ZAP Baseline DAST"]
        TRIVY --> SIGN["GHCR Push + Cosign OIDC + SLSA"]
    end
    SIGN --> ARGO["ArgoCD App-of-Apps + ApplicationSet"]
    ARGO --> ROLLOUT["Helm Chart + Argo Rollouts Canary"]
    ROLLOUT --> KYV["Kyverno Admission Control"]
    KYV --> K8S["Hardened Kubernetes Pods (kind / EKS)"]
    K8S --> OBS["Prometheus SLO Alerts + Grafana + Runbooks"]
    OBS -.->|Canary Success Rate Gate| ROLLOUT
```

</details>

---

## Defense-in-Depth Security Model

<p align="center">
  <img src="docs/assets/defense-in-depth.svg" alt="Defense-in-Depth 5 Security Layers" width="100%">
</p>

### Security Controls Matrix

| Layer | Threat Mitigated | Automated Control | Standard / Framework |
|---|---|---|---|
| **01 · Code & PR** | Leaked credentials, insecure dependencies, unreviewed changes | `.pre-commit-config.yaml`, Gitleaks full-history scan, Ruff SAST, Dependabot, `CODEOWNERS` | OWASP Top 10 · NIST SSDF |
| **02 · Build & Scan** | Vulnerable OS/library packages, misconfigured Dockerfiles, XSS/clickjacking | Hadolint, Trivy fixable `HIGH`/`CRITICAL` gate + GitHub Security SARIF, OWASP ZAP DAST, strict SHA-256 CSP | CIS Docker · OWASP ASVS |
| **03 · Supply Chain** | Tampered images, unknown provenance, static cloud keys | Syft CycloneDX SBOM, **Cosign keyless OIDC**, **SLSA provenance**, OpenSSF Scorecard, AWS OIDC Terraform | SLSA · OpenSSF |
| **04 · Admission** | CI bypass, `:latest` drift, privileged pods, unsigned images | **Kyverno `ClusterPolicy`** (`disallow-latest`, `non-root`, `ro-rootfs`, `limits`, `verifyImages`), `kubeconform` | CIS Kubernetes · PSS Restricted |
| **05 · Runtime & SRE** | Lateral movement, container escape, silent regressions | `UID 10001`, `drop: ["ALL"]`, `RuntimeDefault` seccomp, default-deny `NetworkPolicy`, Canary auto-abort, SLO alerts + runbooks | CIS Kubernetes · SRE SLOs |

---

## Reviewer Quick Tour (90 Seconds)

| Area | Path | What It Demonstrates |
|---|---|---|
| **Reusable CI/CD & Supply Chain** | [`.github/workflows/`](.github/workflows/) | Parameterized `workflow_call` pipelines: Gitleaks, Ruff, Pytest, Hadolint, Syft SBOM, Trivy blocking gate + SARIF Code Scanning, **Cosign keyless OIDC**, **SLSA attestation**, executive Job Summaries, OWASP ZAP DAST, and OpenSSF Scorecard. |
| **Hardened Service & Status UI** | [`app/`](app/) | Zero-external-dependency Python service with dark-mode **Status Dashboard UI** (`/ui` & browser content-negotiation on `/`), strict **SHA-256 CSP**, graceful `SIGTERM` draining, structured JSON logs, `/metrics`, and 8 contract tests. |
| **Policy-as-Code (Kyverno)** | [`policies/kyverno/`](policies/kyverno/) | Enforced `ClusterPolicy` rules (non-root, read-only rootfs, `drop: ALL`, no `:latest`, resource limits, Cosign OIDC signature verification) with pass/fail unit tests (`kyverno test`) run in CI. |
| **Hardened Helm Chart** | [`charts/demo-service/`](charts/demo-service/) | Non-root `UID 10001`, `readOnlyRootFilesystem`, `RuntimeDefault` seccomp, default-deny `NetworkPolicy`, `HPA`, `PDB`, `ServiceMonitor`, and `dev`/`prod` overlays validated by `helm lint`, `kubeconform`, `kyverno apply`, and `trivy config`. |
| **GitOps & Progressive Delivery** | [`gitops/`](gitops/) | Scoped ArgoCD `AppProject`, `root-app.yaml`, `ApplicationSet` (auto-sync `dev`, manual promotion `prod`), plus **Argo Rollouts** Canary (`20% → 50% → 100%`) gated by Prometheus `AnalysisTemplate`. |
| **Cloud IaC (Terraform)** | [`infra/terraform/`](infra/terraform/) | Modular AWS GitHub Actions OIDC federation (zero static keys) + KMS-encrypted immutable ECR with `scan_on_push`, validated by `terraform fmt/validate` and `trivy config`. |
| **Linux Hardening (Ansible)** | [`infra/ansible/linux-hardening.yml`](infra/ansible/linux-hardening.yml) | Idempotent CIS-aligned server hardening playbook (SSH, `sysctl`, `auditd`, `fail2ban`, unattended upgrades), linted via `ansible-lint`. |
| **SRE Observability** | [`observability/`](observability/) | Prometheus SLO alert rules (`HighErrorRate`, `PodCrashLooping`, `TargetDown`) linked directly to runbooks, plus importable Grafana dashboard JSON. |
| **ADRs, Runbooks & Demo Guide** | [`docs/`](docs/) | 4 Architecture Decision Records ([`docs/adr/`](docs/adr/)), 3 operational runbooks ([`docs/runbooks/`](docs/runbooks/)), and a [5-Minute Interview Walkthrough](docs/INTERVIEW-WALKTHROUGH.md). |

---

## Quick Verification Locally

A self-documenting [`Makefile`](Makefile) provides single-command Developer Experience:

```bash
make help        # List all platform commands
make verify-all  # Run unit/security tests, Helm lint/render, YAML/JSON & Kyverno checks
make docker-run  # Build & run hardened container (--read-only, --cap-drop=ALL) -> http://127.0.0.1:8080/ui
make up          # Bootstrap local kind cluster + ArgoCD App-of-Apps
make up-obs      # Bootstrap kind + ArgoCD + Kyverno + Prometheus/Grafana
make demo-traffic # Generate live HTTP traffic to animate /metrics and Grafana panels
```

<details>
<summary>Run individual commands without Make</summary>

#### 1. Unit & security-header contract tests
```bash
PYTHONPATH=app pytest -v app/tests
```

#### 2. Validate Helm chart (`dev` & `prod` overlays)
```bash
helm lint charts/demo-service -f charts/demo-service/values-dev.yaml
helm lint charts/demo-service -f charts/demo-service/values-prod.yaml
helm template demo-prod charts/demo-service -n demo-prod -f charts/demo-service/values-prod.yaml
```

#### 3. Build & run the hardened container locally
```bash
docker build -t demo-service:local -f app/Dockerfile app
docker run --rm -p 8080:8080 --read-only --cap-drop=ALL --security-opt=no-new-privileges:true demo-service:local
# Open http://127.0.0.1:8080/ui in your browser, or test via CLI:
curl -i http://127.0.0.1:8080/healthz
curl -s http://127.0.0.1:8080/api/v1/info
curl -s http://127.0.0.1:8080/metrics
```

#### 4. Bootstrap full local Kubernetes stack (`kind`)
```bash
./scripts/local-bootstrap.sh --with-kyverno --with-observability
```

</details>

---

## Architecture Decisions & Design Highlights

- **Pragmatic DevSecOps gating ([ADR-001](docs/adr/001-blocking-vs-advisory-security-gates.md)):** Deterministic controls always block; Trivy CVE gates filter `ignore-unfixed: true` so teams fix actionable vulnerabilities instead of bypassing noisy pipelines.
- **Pull-based GitOps ([ADR-002](docs/adr/002-gitops-pull-model-with-argocd.md)):** ArgoCD reconciles desired state from Git with zero long-lived cluster credentials in CI and continuous drift remediation.
- **Zero static cloud credentials ([ADR-003](docs/adr/003-oidc-keyless-cloud-auth.md)):** Short-lived GitHub OIDC tokens scoped strictly to repository and branch replace IAM access keys.
- **End-to-end cryptographic provenance ([ADR-004](docs/adr/004-supply-chain-attestation-and-admission-control.md)):** Cosign keyless signing + SLSA provenance in CI paired with Kyverno admission control in Kubernetes close both the artifact-tampering and CI-bypass gaps.
- **Zero runtime dependency bloat:** `demo-service` relies exclusively on Python's standard library — delivering a polished dark-mode Status Dashboard with a computed **SHA-256 CSP** (`unsafe-inline` forbidden) while keeping the container CVE surface near zero.
- **Explicit, auditable exceptions:** Any scanner exception (such as AWS's API requirement for `*` on `ecr:GetAuthorizationToken`) is narrowly scoped and documented inline rather than disabling rules globally.
