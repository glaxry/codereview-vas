# Phase 3 sandbox hardening

## Execution profiles

`phase3-profile.json` is the build/test profile. It is non-root, read-only, deny-network, drops all
capabilities, uses builtin seccomp and no-new-privileges, isolates IPC, bounds open files/PIDs/CPU/
memory/tmpfs/wall time, and mounts neither host credentials nor the Docker socket. Worktrees and
writable layers are unique per task and are destroyed after every terminal outcome.

`dependency-prepare-profile.json` is separate. It requires locked hashes, mounts source read-only,
cannot execute repository code, and uses a disposable cache. Its only network path is an external
egress proxy restricted to `pypi.org` and `files.pythonhosted.org`. If that proxy is absent,
dependency preparation is denied; build/test network policy is never relaxed.

## Local verification

```powershell
python -m uv run python -m tools.check_phase3_sandbox
python -m uv run python -m tools.generate_phase3_supply_chain --refresh-trivy-db
python -m uv run python -m tools.generate_phase3_supply_chain
```

The first command performs live negative checks for non-root identity, read-only rootfs, network,
environment/socket access, PID fan-out, memory, disk, and wall time. The second generates SPDX,
Trivy, OSV, redacted secret-scan, image digest, provenance signature, and verification evidence
below `.artifacts/phase3/`. Trivy DB refresh is an explicit trusted preparation step; the Gate scan
uses the persisted current DB with `network=none`, `--skip-db-update`, and `--offline-scan`. A missing
or expired DB is inconclusive and cannot be treated as a clean scan. The ephemeral Cosign private key
is deleted in a `finally` block even when signing or verification fails.

Docker Desktop 29.4.1 currently advertises builtin seccomp and cgroup namespaces, but not daemon
rootless mode, AppArmor, or `runsc`. The compatibility record therefore reports
`production_ready=false`; this is not represented as completed gVisor work.
