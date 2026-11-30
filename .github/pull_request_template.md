## Summary

<!-- Describe what changed and why. Link relevant ADRs or runbooks if applicable. -->

## DevSecOps Verification Checklist

- [ ] No secrets, tokens, or static cloud credentials introduced (`gitleaks` clean)
- [ ] Unit & security-header contract tests pass (`make test`)
- [ ] Helm charts lint & render cleanly for `dev` and `prod` (`make helm-check`)
- [ ] Kubernetes manifests comply with Kyverno admission policies (non-root, read-only rootfs, pinned tag, limits)
- [ ] Documentation / ADRs / Runbooks updated if architecture or operational behavior changed
