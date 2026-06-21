# Memory conflict resolution runbook

## Trigger

Use this runbook when new verified evidence contradicts a current Memory or a
stale/incorrect Memory may have been injected into prior tasks.

## Procedure

1. Confirm the conflict set is `open`; automatic retrieval is already frozen.
2. Verify every member has the same tenant, repository and subject scope.
3. Review all source and verification artifacts at their recorded commit
   ranges. Never resolve from embeddings or summaries alone.
4. Record the human actor, rationale and immutable decision artifact.
5. Select one fact, scope multiple non-overlapping facts, or reject all facts.
6. Add supersedes edges for replaced facts; reject the operation if it creates
   a cycle.
7. Rebuild BM25/vector projections and confirm stale/conflicted facts return no
   injectable hits.
8. Query `task_memory_usages` for affected tasks and schedule re-review or
   withdrawal notices under the owning product policy.

## Recovery

If projection rebuild or index quality validation fails, keep the old code
index generation active but continue blocking the conflicted Memory IDs. Do
not reopen automatic injection to restore availability.
