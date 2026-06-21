# Phase 3 validation record

- Date: 2026-06-21
- Gate: `python -m tools.phase3_gate`
- Result: PASS for local development and acceptance
- Duration: 227.6 seconds
- Phase 4: not started

## Regression and focused results

The Gate ran Phase 0–2 first. Phase 0–1 reported 66 unit, 87 contract, 29 integration, one E2E,
one replay and 29 security tests. Phase 2 then reported six contract/evaluation, 19 unit, ten
integration, two security and one replay tests. Phase 3 reported three contract/evaluation, 13
unit and ten security tests. The symlink-creation test was skipped only on the Windows host because
the current account lacks symlink permission; archive links/traversal remained covered and Docker
filesystem isolation ran live.

Schema, Golden JSON, OpenAPI, TypeScript and Python client generation were drift-free. PostgreSQL
migration recovery, RLS/integration, event compatibility, replay, prompt manifest, sensitive-data
checks and Phase 0–2 offline evaluations remained green.

## Sandbox evidence

The Phase 3 verifier image resolved to
`sha256:7644158b2b91e5f731bef01bb0535aef135bdc77b337f11e23c79f336324bf02`.
Live negative checks passed for non-root UID, read-only rootfs, deny-network, hidden host environment,
hidden Docker socket, PID fan-out, memory exhaustion, tmpfs disk fill, worktree disk budget and
wall-time termination.

Docker Desktop advertised builtin seccomp and cgroup namespaces. It did not advertise daemon
rootless mode, AppArmor or `runsc`; consequently the generated compatibility evidence records
`production_ready=false`. gVisor was not claimed as implemented.

## Supply-chain evidence

Digest-pinned tool containers generated an SPDX 2.3 SBOM, Trivy image report, OSV lockfile report,
redacted tracked-source secret report and Cosign provenance signature. Results were zero fixed
High/Critical vulnerabilities, OSV exit code zero and zero secret findings. The local acceptance
signature used an ephemeral key; its private key was deleted. Generated evidence is under
`.artifacts/phase3/` and is intentionally not committed.

## Gate decision

Phase 3 is accepted for local engineering. Production multi-tenant execution remains blocked until
rootless daemon, AppArmor or an approved equivalent, gVisor `runsc`, and managed CI signing pass the
same negative and compatibility checks. No Patch was committed, pushed, published or merged, and
Phase 4 remains unauthorized.
