# Backup and restore

Owner: Data/Storage SRE. Version: 1.0.0.

The local readiness target is RPO 60 seconds and RTO 5 seconds for the tiny
fixture bundle. These are measured fixture targets, not production claims. The
production objective is RPO 5 minutes and RTO 30 minutes and remains unverified
until an authorized production-scale restore drill is run.

Backups must include a PostgreSQL 16 custom-format dump, Artifact metadata,
Artifact content, the checked-in Schema Registry and critical configuration.
`codereview_mas_operations.create_backup` rejects missing components and
symlinks; restore rejects traversal, unexpected entries, size or digest drift.
Production operators must run `pg_restore --list` and restore into an isolated
database before switching traffic. No script in this repository targets a
production endpoint by default.
