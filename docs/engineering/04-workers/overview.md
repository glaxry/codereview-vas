# D04 Phase 1 Worker contracts

- Status: Implemented for the strict Phase 1 contract/runtime gate
- Owner: Maintainer / D04 Worker owners
- Schemas: `packages/contracts/schemas/`

Phase 1 defines all six Worker contracts. Change Intelligence, Review, Issue
Judge and Report support the read-only review slice. Patch Synthesis and
Verification use explicit deny-by-default handlers: their envelopes and
lifecycle behavior are testable, but Patch generation and repository execution
remain Phase 2 non-goals.

Every command inherits `CommandEnvelope`: command/task/tenant IDs, stable
idempotency key, attempt, UTC deadline, lease, trace context, workflow version
and model/tool budget. Worker payloads contain only typed fields and
`ArtifactRef` values. Lifecycle events are Started, Completed,
PartiallyCompleted, Failed and Cancelled; heartbeat uses the existing
`WorkerHeartbeatRecordedEvent`.

`phase1_worker_policies()` is the executable source for permissions, timeouts,
maximum attempts and retry rules. Closed error codes distinguish invalid input,
policy denial, deadline, heartbeat expiry, cancellation, resource exhaustion,
tool/model/schema failure, missing Artifact and late result.

## Shared execution semantics

- Artifact commit precedes any event referencing it.
- Duplicate idempotency keys return the first result and do not call providers.
- Invalid input and policy denial never retry; bounded tool failure may retry.
- Deadline and cancellation are checked before each side effect boundary.
- Expired leases become terminal; late or duplicate results are rejected.
- Repository content is untrusted data and cannot request tools or alter policy.
- `codereview_mas_worker` is an independently packageable lifecycle runtime.
  It validates output Artifact bodies before producing Completed events.

## Verification

```powershell
uv run pytest tests/unit/workflow tests/contract/contracts -q
uv run pytest tests/integration/workflow tests/replay -q
```
