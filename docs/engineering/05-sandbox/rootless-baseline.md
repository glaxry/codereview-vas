# D05 Docker Desktop sandbox baseline

The Phase 1 image is digest-pinned and runs as UID/GID 65532. The task profile
requires a read-only root filesystem, dropped capabilities, no-new-privileges,
deny-all network, bounded PID/memory/CPU/wall time and disposable tmpfs mounts.

Docker Desktop is the canonical local runtime. Daemon-level rootless mode is
not required locally; the runtime check verifies the effective container
restrictions instead. Run:

```powershell
uv run python -m tools.check_sandbox_baseline --runtime
```

Repository scripts and local Gate commands must not depend on WSL. Writable
layers are never reused after untrusted execution.

The image build applies currently available Debian security updates before the
non-root user is selected. The supply-chain gate rejects remaining fixed
HIGH/CRITICAL findings and emits an SPDX JSON SBOM, Trivy JSON scan, immutable
image digest statement, Cosign signature and public verification key:

```bash
python -m tools.generate_sandbox_attestations
```

Generated evidence is stored under `.artifacts/sandbox/phase1/` and is not
committed. Local validation uses a disposable signing key and keeps only the
public key. Release CI must pass `--cosign-key` for a managed key (or adapt the
same statement to an approved workload identity); private keys must never be
stored in this repository. Production additionally requires the documented
gVisor boundary; the Docker Desktop baseline does not weaken that requirement.
