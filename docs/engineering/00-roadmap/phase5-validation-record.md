# Phase 5 validation record

- Date: 2026-06-21
- Gate: PASS
- Command: `uv run python -m tools.phase5_gate`
- Duration: 320 seconds
- Production promotion: **HOLD** pending explicit authorization and environment acceptance

## Results

- Telemetry redaction, bounded attributes, sampling and end-to-end span
  correlation are covered by unit, integration and security checks.
- Alert/SLO/dashboard/runbook links and disabled deployment templates are
  validated statically.
- Backup/restore, tenant-scoped DLQ actions and six fault drills use only local
  fixtures and record no external side effects.
- Capacity evidence contains ten measured local Docker samples and three
  separately labelled assumptions; measured P50/P95 sandbox time is 461/826 ms.
- ACP v1 covers negotiation, versioned mapping, dirty snapshot identity,
  reconnect equivalence, duplicate delivery and idempotent actions.

- Complete Phase 0-4 regression chain passed.
- Global suites: 105 unit, 108 contract, 36 integration, 1 E2E, 1 replay and
  36 security tests passed; one existing Windows symlink test was skipped.
- Focused Phase 5 suites: 1 ACP contract, 1 evaluation contract, 12 unit,
  2 integration and 4 security tests passed; all 6 offline evaluation cases
  passed without external side effects.
- Ruff, mypy (186 source files), Markdown, OpenAPI/client, contract/Golden,
  compatibility, migration recovery, sensitive-information and capacity drift
  checks passed.
- Static readiness evidence validates 4 SLOs, 10 alerts, 10 dashboard panels
  and 6 fault drills.

## Boundary

The PASS applies to local engineering readiness. Production promotion remains
on HOLD for the six approvals listed in the readiness report. Docker Desktop
reported `rootless=false`, AppArmor unavailable and gVisor unavailable, so the
Gate does not represent production sandbox acceptance.

## Final production-readiness acceptance, 2026-06-22

- Initial run: failed before tests because Docker Desktop was not running.
- Second run: reached migration recovery, then failed because the disposable
  PostgreSQL service was not running.
- Environment recovery: started only the documented local Docker Desktop and
  `deploy/docker/compose.phase0.yml` PostgreSQL service.
- Authoritative rerun: `uv run python -m tools.phase5_gate` passed in 292.4
  seconds from the beginning.
- Additional focused review: 16 observability, capacity, operations, ACP and
  security tests passed.
- Supply chain: verifier digest matched the local image; SPDX SBOM, Trivy,
  OSV, secret scan and local Cosign verification passed; no private key was
  retained.
- Repository defects fixed during acceptance: none.
- Final production decision: **NOT_READY** because production isolation,
  managed signing, production-scale DR/capacity, live alert delivery,
  multi-replica rollout/rollback and cloud least-privilege evidence remain
  unverified.
