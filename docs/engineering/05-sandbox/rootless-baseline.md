# D05 rootless sandbox baseline

The Phase 1 image is digest-pinned and runs as UID/GID 65532. The task profile
requires a read-only root filesystem, dropped capabilities, no-new-privileges,
deny-all network, bounded PID/memory/CPU/wall time and disposable tmpfs mounts.

Production uses a Linux rootless Docker daemon and `runsc`; SBOM, vulnerability
scan and signature attestations are release requirements. Writable layers are
never reused after untrusted execution.

Docker Desktop can exercise container restrictions but its engine does not
advertise daemon-level rootless mode. Use an independent Linux rootless daemon
(WSL2 is acceptable for local validation) and run the authoritative check:

```bash
uv run python -m tools.check_sandbox_baseline --runtime --require-rootless-engine
```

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
stored in this repository.
