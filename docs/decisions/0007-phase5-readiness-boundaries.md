# ADR-0007: Phase 5 local readiness boundaries

Status: accepted. Date: 2026-06-21.

Phase 5 adds an additive ACP v1 contract and four replaceable core packages:
observability, operations, capacity and ACP. OpenTelemetry API/SDK is the only
new third-party production dependency. Exporters and infrastructure remain
configuration concerns; tests use an in-memory exporter and no public network.

Backup and drill code accepts only caller-supplied local/fixture targets. Deploy
files are disabled templates. Production provisioning, deployment, traffic,
notifications, secret access and image publication are explicitly excluded.
Existing Phase 3 production blockers remain authoritative.
