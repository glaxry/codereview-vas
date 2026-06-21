# Phase 2 validation record

- Date: 2026-06-21
- Scope: Python Patch candidates and isolated verification only
- Phase 3: Entry permitted; not started

## Evidence

The post-fix `python -m tools.phase2_gate` run passed in 156.4 seconds.

| Area | Evidence |
| --- | --- |
| Phase 1 regression | 53 unit, 84 contract, 29 integration, 1 E2E, 1 replay and 19 security tests passed |
| Phase 2 focused tests | 6 contract/eval, 6 unit, 10 integration, 2 security and 1 replay tests passed |
| Candidate behavior | Two candidates independently verified; fail-to-pass, pass-to-pass, diff line/branch coverage and static delta retained |
| Failure behavior | Non-applicable Patch, pre-existing failure, cancellation, budget timeout and late result scenarios passed |
| Sandbox | UID 65532, deny network, read-only root, no capabilities/no-new-privileges and bounded resources |
| Image | `sha256:7644158b2b91e5f731bef01bb0535aef135bdc77b337f11e23c79f336324bf02` |
| Evaluation | Five classes, 1.0 fixture outcome accuracy, 2467 ms mean fixture latency and zero model cost |
| Drift | Schema, Golden JSON, OpenAPI, TypeScript client and Python client checks passed |

## Verdict

**PASS after re-acceptance audit.** Retry identity now hashes stable business
inputs instead of per-delivery command ID, attempt, deadline, lease and trace
metadata. An `attempt=2` delivery returns the first committed terminal result
without a second handler call, while changed Worker input still raises an
idempotency conflict. The behavior is covered by the Phase 2 integration suite.

Phase 3 entry is permitted, but Phase 3 was not started. No automatic commit, push, pull
request, merge or Phase 3 functionality was added. Production use still
requires the formal CI signing identity and gVisor boundary recorded in D05.
This run used the canonical Docker Desktop environment with all container-level
restrictions passing.
