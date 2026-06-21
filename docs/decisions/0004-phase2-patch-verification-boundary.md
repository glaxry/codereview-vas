# ADR-0004: Isolate Phase 2 Patch generation and verification

- Status: Accepted for Phase 2
- Date: 2026-06-21

## Context

Phase 1 accepts grounded review Issues but intentionally denies repository
mutation and code execution. Phase 2 must propose minimal Python patches and
measure their behavior without allowing a model, API process, candidate or retry
to cross the established trust boundary.

## Decision

1. Patch proposals are untrusted data. Workflow code validates their accepted
   Issue, immutable base SHA, target blob hashes, file/line limits and test-file
   policy before storing a `PatchCandidate` Artifact.
2. The API remains a control plane. Only the Verification Worker can request
   repository-code execution, through `packages/verification` and a D05 sandbox
   profile. Patch Synthesis cannot execute repository code.
3. Baseline and every candidate use separate detached Git worktrees and separate
   task-scoped caches. The same base commit is the only shared input. Cleanup is
   mandatory on every terminal path.
4. Runtime containers are non-root, network-denied, capability-free,
   no-new-privileges, resource/time bounded and receive no host secrets. The
   workspace is the only writable repository mount.
5. Verification facts originate from tool output. They are stored as immutable
   Artifacts before their references appear in events. A model cannot create or
   change `CheckResult`, `VerificationResult` or `PolicyDecision` facts.
6. Missing or unreliable facts yield `INCONCLUSIVE`. A deterministic hard gate
   requires successful apply/build, complete fail-to-pass/pass-to-pass evidence,
   no new regression, required diff coverage and permitted file changes.
7. Only hard-gate survivors receive a soft score. Ranking uses explicit metrics
   and a stable candidate-ID tie-breaker, so identical inputs replay identically.
8. Duplicate commands, retries and late results cannot publish a second
   candidate, verification, event or external side effect.

## Contract impact

The Phase 2 contract revision is additive within the unreleased v1 schema set:
typed target blobs, typed test commands, normalized check/failure categories,
explicit inconclusive decisions, baseline provenance, changed-line/branch
coverage and deterministic candidate ranking. Generated Schema/Golden/client
artifacts must be updated in the same change. No Phase 1 event meaning changes.

## Consequences

- Phase 2 can execute only Python repository checks through the sandbox boundary.
- Docker/rootless availability and the pinned verifier image are Gate
  prerequisites; infrastructure absence cannot be reported as a candidate fail.
- Worktree creation and cleanup stay on the trusted host worker, while repository
  commands run inside the bounded execution environment.
- Automatic commit, push, pull-request creation, merge and high-risk acceptance
  remain prohibited.
