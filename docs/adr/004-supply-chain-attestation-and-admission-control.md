# ADR-004: Keyless Supply Chain Attestation & Kubernetes Admission Control

- **Status:** Accepted
- **Date:** 2026-11-30

## Context

Scanning container images in CI (`Trivy`, `Hadolint`) is necessary but insufficient on its own:

1. **Artifact tampering / provenance gap:** Without cryptographic signing and build provenance, a Kubernetes cluster cannot verify that an image pulled from a registry was actually produced by our trusted CI pipeline from a reviewed commit.
2. **CI bypass risk:** Even with strict Helm and IaC checks in GitHub Actions, a misconfigured manual `kubectl apply` or third-party manifest could deploy a privileged container, a mutable `:latest` image, or an unbounded pod directly to the cluster.
3. **Static signing key sprawl:** Managing long-lived GPG/Cosign private keys inside CI secrets introduces key rotation overhead and compromise blast radius.

## Decision

Implement a two-sided supply chain and admission control architecture:

1. **Keyless CI signing & provenance (`reusable-devsecops-ci.yml`):**
   - Sign every pushed GHCR image digest with **Cosign keyless mode** using GitHub Actions OIDC (`id-token: write`), backed by Sigstore Fulcio and the Rekor transparency log.
   - Generate a **SLSA Build Provenance Attestation** (`actions/attest-build-provenance@v4`) linked to the immutable image digest alongside a CycloneDX SBOM (`Syft`).
   - Publish Trivy results in **SARIF** format to GitHub Code Scanning alongside the branch-policy blocking gate.
2. **Cluster-level Policy-as-Code (`policies/kyverno/`):**
   - Enforce Kubernetes Pod Security Standards (non-root UID, `readOnlyRootFilesystem`, `drop: ["ALL"]`, resource requests/limits, no `:latest`) via **Kyverno `ClusterPolicy`** manifests.
   - Include a dedicated `verifyImages` policy (`policies/kyverno/supply-chain/verify-image-signature.yaml`) that verifies GHCR images against our repository's GitHub OIDC issuer and workflow subject before scheduling pods in `demo-prod`.
   - Unit-test all admission policies in CI (`kyverno test`) and apply them against rendered Helm manifests (`kyverno apply`) on every PR.

## Consequences

- **Positive:** Eliminates long-lived signing keys, provides cryptographic end-to-end provenance from Git commit to Kubernetes pod, and catches policy regressions both at PR time and at cluster admission time.
- **Trade-off:** Enforcing `verifyImages` requires cluster egress (or an air-gapped mirror) to verify Sigstore transparency log entries and adds ~100–300ms latency during pod admission. Local `kind` clusters run admission hardening policies offline while signature verification targets `demo-prod`.
