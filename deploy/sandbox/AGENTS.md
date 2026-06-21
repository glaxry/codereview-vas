# Sandbox Working Agreement

This directory defines the untrusted-code execution boundary.

- Local acceptance uses Docker Desktop with the Phase 3 profile. Do not describe its daemon as rootless.
- Build/test containers always use `network=none`, non-root UID/GID 65532, read-only rootfs,
  all capabilities dropped, `no-new-privileges`, builtin seccomp, resource limits, and no host
  socket, credentials, or control-plane mounts.
- Dependency preparation is a separate stage. It mounts source read-only, cannot execute
  repository code, requires lock hashes, and can reach only the explicit egress-proxy allowlist.
- Every writable layer is task-scoped and destroyed after execution; it cannot enter a warm pool.
- Production multi-tenant execution additionally requires a rootless daemon and gVisor `runsc`.
  Docker Desktop does not satisfy that production requirement.
- Never weaken a denial to accommodate a fixture. Return `PolicyDenied` or `SecurityFinding`.
