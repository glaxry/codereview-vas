# Patch Synthesis Worker contract

## Phase 1 behavior

Consumes a versioned Patch command referencing accepted Issue and Context
Artifacts. The Phase 1 runtime always returns `WORKER_POLICY_DENIED`; it has no
workspace, model, network, repository mutation or code-execution permission.

Retries are disabled. Cancellation, deadline, lease and duplicate-command
semantics use the common Worker runtime. Actual Patch generation is Phase 2 and
requires a new authorization plus the D05 execution gate.
