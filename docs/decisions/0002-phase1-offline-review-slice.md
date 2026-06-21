# ADR-0002: Phase 1 offline Python review slice

- Status: Accepted
- Date: 2026-06-20
- Owners: Maintainer / Phase 1 owners

## Decision

Phase 1 implements a Python-only, read-only review path. The control plane never
opens repositories. Change Intelligence is the only Worker with repository
access, and it uses argument-array Git commands plus Python AST and Tree-sitter
without importing or executing repository modules.

The Review Worker receives only bounded, source-attributed Context Pack
artifacts. It can output hypotheses but cannot publish Issues. A deterministic
Issue Judge requires a changed code location and immutable evidence before an
Issue becomes accepted. Reports and invocation metadata are immutable local
artifacts.

Tests use `StaticFakeProvider`; provider credentials in `.env` are neither read
nor required. The local Artifact Store and in-memory API store are MVP adapters,
not production durability claims.

## Security boundary

This slice executes no repository code, shell command declared by a repository,
build, test, hook or model-requested tool. Therefore a code-execution sandbox is
not part of this scoped implementation. Rootless container execution remains a
prerequisite for the later phase that runs untrusted code; this ADR does not
authorize weakening that requirement.

## Consequences

- Python call edges are bounded, confidence-labelled static approximations.
- API requests refer to registered repository IDs and SHAs, never host paths.
- A production provider adapter and durable API store remain deployment work.
- Patch generation and repository mutation remain prohibited.
