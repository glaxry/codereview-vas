# Database Migration Instructions

## Rules

- Use expand/contract migrations for schema changes consumed by running services.
- Every tenant-owned table must have non-null `tenant_id`, RLS enabled, and negative cross-tenant tests.
- Do not add a large-table non-null column with a blocking one-step backfill.
- Do not silently cascade-delete audit events, verification records, or memory provenance.
- Destructive changes require an ADR, backup plan, measured lock impact, and explicit approval.
- If downgrade is unsafe, document a tested restore/forward-recovery procedure instead of a fake downgrade.
- Migration names follow `YYYYMMDD_HHMM_<ticket>_<description>`.

## Required verification

- Upgrade from an empty database.
- Upgrade from the previous release schema.
- RLS negative tests.
- Core query `EXPLAIN (ANALYZE, BUFFERS)` checks where indexes change.
- Backfill restart and idempotency test where applicable.