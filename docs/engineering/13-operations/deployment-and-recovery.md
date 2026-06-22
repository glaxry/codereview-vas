# Deployment, upgrade and recovery

Version 1.0.0. Owner: Platform/SRE.

`deploy/mvp/config.example.yaml` is a single-region local/test profile.
`deploy/production/config.example.yaml` is a non-executable target profile with
HA PostgreSQL, durable workflow/messaging, object storage, managed identity,
OTel and `runsc`. Both templates keep deployment disabled. Secret values are
references to environment, KMS or workload identity and never repository data.

Release stages are build/SBOM/scan/sign, disposable migration rehearsal,
canary control plane, compatible Workers, projection validation, then explicit
human promotion. Database changes use expand → dual-read/write/backfill →
contract in a later release. Rollback first stops promotion, restores the prior
component image and keeps expanded Schema; destructive downgrade is prohibited.
Artifact and event formats remain readable across the rollback window.

Actual cloud resources, image pushes, alerts, production credentials, traffic
changes and production rollback require separate authorization.
