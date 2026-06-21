# ADR-0003: Strict Phase 1 completion boundaries

- Status: Accepted
- Date: 2026-06-20
- Owners: Maintainer / Phase 1 owners

## Decision

The strict v2.1 Phase 1 gate contains all six Worker contracts. Patch Synthesis
and Verification remain deny-by-default contract/runtime stubs in Phase 1: they
may validate envelopes and emit a policy-denied failure, but they may not write
a worktree, generate a diff, execute repository code or call a paid model.

Worker success publication must validate every output `ArtifactRef` against the
configured Artifact Store before emitting a completed event. The API applies
authentication, tenant binding, RBAC, bounded rate limiting and audit before
state access. Webhook payloads are authenticated before parsing or enqueueing.

The D05 baseline defines a non-root task container with a read-only root
filesystem, no capabilities, no-new-privileges, PID/memory/CPU limits and
deny-network execution. A daemon-level rootless assertion is only PASS when the
Docker engine advertises `rootless`; Docker Desktop may validate container
restrictions but cannot satisfy that assertion by configuration inside a
container.

## Consequences

- Phase 1 still performs no Patch synthesis or repository-code execution.
- Phase 2 remains blocked until the D05 daemon and isolation gate passes on a
  Linux rootless runner and the maintainer explicitly authorizes execution.
- Public API additions are backward-compatible; existing routes remain valid.
- Secrets and raw repository content are excluded from lifecycle events, audit
  records and model invocation metadata.

## Fulfillment

On 2026-06-20 the maintainer authorized enabling the D05 environment. An
independent WSL2 Ubuntu rootless Docker daemon passed the daemon and isolation
checks, and the image supply-chain command produced a verified SBOM, clean
HIGH/CRITICAL vulnerability result, image digest and Cosign signature bundle.
This satisfies the Phase 2 entry prerequisite without implementing Phase 2.
