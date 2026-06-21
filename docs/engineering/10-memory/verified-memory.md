# Verified commit-aware memory

## Owned objects

`packages/contracts/phase4.py` defines `ValidityRange`,
`MemoryVerification`, `SemanticFact`, `EpisodicCase`, `ProceduralPolicy`,
`SupersedesEdge` and `MemoryUsage`. `packages/memory` owns curation,
invalidation, conflicts and retrieval. PostgreSQL stores authoritative facts;
ranker vectors are disposable.

Every accepted Memory includes tenant, repository, branch, valid-from/to
commits, subject fingerprints, immutable source artifacts, verification
method, confidence, freshness, creator and schema version. Artifact tenant IDs
must match the Memory tenant.

## Write gate

Accepted sources are:

- deterministic tool facts;
- a fail-to-pass verification case;
- explicit human confirmation;
- a repeatedly verified procedure.

Model hypotheses, rejected Issues, raw Agent logs and raw Prompts are rejected
before persistence. The database independently requires
`verification_status='verified'` and a compatible typed payload.

## Lifecycle

| Change | State | Automatic Prompt injection |
| --- | --- | --- |
| Content unchanged | `current` | Allowed after scope filtering |
| Implementation changed compatibly | `needs_revalidation` | Denied |
| Symbol deleted or contract changed | `stale` | Denied |
| Contradictory verified evidence | `conflicted` | Denied |

Stale transitions close the validity range at an explicitly supplied last
valid commit. They never infer commit order lexically.

## Retrieval and impact tracing

Retrieval first filters by tenant, repository, branch, Git-ancestry callback,
symbol fingerprints, current freshness and open-conflict membership. BM25 and
optional cosine ranking operate only on that safe set. Vector deletion or
rebuild does not alter source facts.

`task_memory_usages` and `task_index_usages` persist the exact memory IDs,
selection artifact and index artifact consumed by a task. These links use
restrictive deletion and support retrospective withdrawal analysis.
