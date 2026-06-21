# ADR-0006: Phase 4 verified memory and rebuildable index boundary

- Status: Accepted
- Date: 2026-06-21

## Decision

Long-term memory stores only typed `SemanticFact`, `EpisodicCase` and
`ProceduralPolicy` objects whose evidence is a deterministic tool fact,
fail-to-pass result, explicit human confirmation or repeatedly verified
procedure. The Phase 0 `MemoryRecord` remains readable for compatibility but
is not accepted by the Phase 4 curator.

PostgreSQL is the memory source of truth. Every Memory row is bound to tenant,
repository, branch and commit validity, and every provenance reference uses a
tenant-safe restrictive foreign key. BM25 and vector representations are
deletable derived projections and cannot recreate or override source facts.

Open conflicts freeze automatic retrieval for every member. Only an explicit
human resolution with actor, reason and immutable source artifact can resolve
a conflict. Supersedes relationships form an acyclic auditable graph.

Python index generations and shards are immutable and content-addressed.
Changed content or `parser_version` creates a candidate generation. Quality is
checked before a single active-generation pointer is switched; failure leaves
the previous generation active. Calls that cannot be resolved remain explicit
unresolved edges with method and confidence rather than being promoted to
precise references.

## Consequences

- No model hypothesis, rejected Issue, raw Prompt or raw Agent log can be
  persisted through the Phase 4 write path.
- Retrieval applies tenant/repository/branch/commit/symbol filters before
  lexical or vector ranking.
- Parser upgrades require a dual-index rebuild and may be rolled back without
  mutating the previous generation.
- Phase 4 introduces one internal workspace package and no external production
  dependency.
- TypeScript and Java indexing remain outside Phase 4.
