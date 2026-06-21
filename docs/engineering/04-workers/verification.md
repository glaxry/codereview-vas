# Verification Worker contract

## Phase 1 behavior

Consumes a versioned Verification command referencing a PatchCandidate
Artifact. The Phase 1 runtime always returns `WORKER_POLICY_DENIED`; it cannot
create a sandbox or execute repository code.

Retries are disabled. Cancellation, deadline, lease and duplicate-command
semantics use the common Worker runtime. Verification execution is Phase 2 and
requires the D05 rootless isolation gate.
