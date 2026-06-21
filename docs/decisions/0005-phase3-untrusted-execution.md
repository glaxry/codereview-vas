# ADR-0005: Phase 3 untrusted execution and deep-verification boundary

- Status: Accepted
- Date: 2026-06-21

## Decision

Build/test execution uses a digest-pinned, task-scoped Docker container as UID/GID 65532 with
deny-all network, read-only rootfs, all Linux capabilities dropped, `no-new-privileges`, builtin
seccomp, no host IPC/socket/environment/credential mounts, and explicit PID/CPU/memory/tmpfs and
wall-time limits. A writable layer that ran repository code is destroyed and is never warmed.

Dependency preparation is a distinct permission stage: source is read-only, repository code is not
executed, lock hashes are mandatory, cache state is disposable, and outbound access is permitted
only through an allowlisting proxy. Build/test never inherits this network permission.

Phase 3 extends the closed public enums for security, SBOM, touched-mutation, property,
differential, and flaky checks. Detailed scanner output remains an immutable Artifact; the public
contract carries only typed status, failure category, tool identity, ArtifactRef, and environment
digest. Security findings map to `FAIL/SECURITY`, exhausted evidence budgets to
`INCONCLUSIVE/BUDGET`, and mixed flaky reruns to `HUMAN_REVIEW/FLAKY`.

Docker Desktop is accepted for local testing but is not the production multi-tenant boundary.
Production additionally requires a rootless daemon, AppArmor (or an approved equivalent), gVisor
`runsc`, managed signing identity, and an environment-specific compatibility run.

## Consequences

- Missing rootless/gVisor support is reported accurately and cannot be converted into a PASS.
- A local Phase 3 Gate can pass while `production_ready=false`; deployment remains blocked.
- No new Python production dependency is introduced. Trivy, OSV Scanner, and Cosign run from
  digest-pinned tool containers and produce reproducible evidence.
- Hard-gate outcomes remain deterministic and tool-owned; model output cannot rewrite them.
