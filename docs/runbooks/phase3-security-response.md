# Phase 3 security response runbook

1. Stop dispatch for the affected sandbox profile and preserve command, task, tenant, image digest,
   policy version, tool versions and ArtifactRefs. Do not retain the writable container layer.
2. Classify the terminal result as `PolicyDenied/SecurityFinding`; do not retry it as a normal test
   failure. Revoke any exposed credential outside the sandbox and rotate the affected signing or CI
   identity.
3. Quarantine the repository/task and compare the event stream with immutable tool artifacts. Never
   copy raw secret matches into tickets, logs, traces or fixtures.
4. Patch the boundary, add a minimal negative fixture, rebuild from the pinned base digest, regenerate
   SBOM/Trivy/OSV/Cosign evidence, and run `python -m tools.phase3_gate`.
5. Resume only after all prior phase regressions and the relevant attack fixture pass. For production,
   also verify rootless daemon, AppArmor/equivalent and gVisor `runsc` compatibility.

Escalate immediately for host/socket/credential access, cross-tenant visibility, signature failure,
or a container surviving cleanup. Suspected flaky security checks require human review and cannot
unblock a candidate.
