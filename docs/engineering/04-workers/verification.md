# Verification Worker contract

## Phase 1 behavior

Consumes a versioned Verification command referencing a PatchCandidate
Artifact. The Phase 1 runtime always returns `WORKER_POLICY_DENIED`; it cannot
create a sandbox or execute repository code.

Retries are disabled in Phase 1. Phase 2 permits at most two attempts for a
transient tool failure. Retry deliveries retain the stable business
idempotency key while `command_id`, `attempt`, deadline, lease and trace metadata
may change; a previously committed terminal result is returned without calling
the handler again. Changes to workflow, budget or Worker input remain an
idempotency conflict. Cancellation, deadline, lease and duplicate-command
semantics use the common Worker runtime. Verification execution is Phase 2 and
requires the D05 Docker isolation gate.
