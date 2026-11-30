# Progressive Delivery (Argo Rollouts Canary)

This directory contains reference manifests showing how `demo-service` graduates from a standard Kubernetes `Deployment` (used in `dev` for fast iteration) to **metric-gated Canary Progressive Delivery** in `prod`.

## How It Works

1. **Canary Step 1 (20% traffic):** Argo Rollouts shifts 20% of traffic to the new revision and pauses for `2m`.
2. **Automated SLO Gate (`AnalysisTemplate`):** Queries Prometheus for the `demo_service_http_requests_total` 5xx error ratio. If success rate drops below **99%**, the rollout **automatically aborts and rolls back** with zero human intervention.
3. **Canary Step 2 (50% traffic):** Shifts 50% of traffic, pauses `5m`, and re-runs the Prometheus `AnalysisTemplate`.
4. **Full Promotion (100%):** Promotes the verified revision and scales down the previous ReplicaSet.

## Manifests

- [`rollout-canary.yaml`](rollout-canary.yaml) — Hardened `Rollout` spec matching the platform's Kyverno admission constraints (non-root UID `10001`, `readOnlyRootFilesystem`, `drop: ["ALL"]`, resource limits).
- [`analysis-template.yaml`](analysis-template.yaml) — Prometheus-backed `AnalysisTemplate` enforcing the `>= 99%` availability SLO.
