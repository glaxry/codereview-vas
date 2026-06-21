# CodeReview-MAS Execution Plans

## Rules for plans

- One active phase gate at a time.
- Plans describe observable outcomes, not vague implementation intentions.
- Every step names owned files, verification, dependencies, and rollback/recovery impact.
- Update progress and decisions while working.
- Do not mark a step complete until its verification passes.
- If scope changes, record the reason before editing unrelated files.

---

## Active plan: Phase 0 — Contracts, persistence and evaluation foundation

### Status

Phase 0 technical acceptance **PASS**. Approved D01-D03 remediation is applied,
generated artifacts are current and the complete Gate passed on 2026-06-20.
Phase 1 entry is **HOLD** until the maintainer creates or explicitly authorizes
the initial Phase 0 Git baseline; all current paths are still untracked.

### Goal

Build a deterministic and executable Phase 0 foundation for CodeReview-MAS:

- versioned Python contracts and generated JSON Schema;
- PostgreSQL migrations, indexes, RLS and transactional outbox;
- event registry, compatibility checks and deterministic projection replay;
- Prompt manifest validation skeleton;
- deterministic minimal evaluation runner and baseline.

No product review behavior is implemented in this phase.

### Source specifications

- `AGENTS.md`
- `docs/specs/architecture-v2.md`: §3, §4, §9, §11, §12, §13, §17, §21
- `docs/specs/engineering-delivery-v2.1.md`:
  D01, D02, D03, D06 Phase 0 skeleton, D08 Phase 0 skeleton,
  §23.1, §25, §26 and §29
- ADR: `docs/decisions/0001-phase0-foundation.md`.

### Scope

- Python 3.14.4 and uv workspace bootstrap.
- D01 v1.0 common, communication and domain contracts.
- Checked-in Draft 2020-12 JSON Schema and Golden examples.
- Generated and compilable TypeScript contract types.
- Explicit task and issue state-transition validation.
- D02 Phase 0 PostgreSQL 16 schema, indexes, migrations and RLS.
- Append-only task event log and transactional outbox.
- D03 Git-based event Schema Registry and N-1/N compatibility tests.
- Deterministic task-projection replay from an ordered event sequence.
- D06 Prompt manifest model, template hash and reference validation.
- D08 dataset manifest, 20–50 Golden cases, deterministic metrics runner
  and one fixture baseline report.
- Local phase-gate command suitable for later CI integration.
- Docs-as-Code documents and generated-artifact drift checks.

### Non-goals

- Business Workers or orchestration.
- FastAPI endpoints, OpenAPI or frontend.
- Model-provider calls or production prompts.
- Patch generation or command execution.
- Complete Artifact Store implementation; only ArtifactRef contracts and
  artifact metadata persistence are included.
- Redis, Kafka, NATS, Temporal or LangGraph.
- pgvector, code indexing or memory retrieval.
- Full sandbox, production deployment or production credentials.
- Product-quality evaluation claims; the first baseline validates the
  evaluation harness only.

### Preconditions

- [x] Initialize Git with `main` as the default branch.
- [x] Confirm GitHub Actions as the CI provider.
- [x] Select Python 3.14.4 as the project runtime.
- [x] Confirm that the resolved dependency set supports Python 3.14.4.
- [x] Install uv 0.11.23.
- [x] Start Docker Desktop or provide a PostgreSQL 16 test URL.
- [x] Confirm access to the approved Python and npm package registries.
- [x] Confirm production and development dependencies.
- [x] Record package-level owners for D01, D02, D03, D06 and D08.

### Decisions requiring approval

| Decision | Recommendation | ADR required? |
| --- | --- | ---: |
| ID representation | UUIDv4 in DB and canonical UUID strings on the wire | Yes |
| Python layout | Python 3.14.4 uv workspace with independent boundary packages | Yes |
| Relational boundary | Add `packages/persistence/` | Yes |
| Unknown event fields | Strict producer, tolerant versioned consumer | Yes |
| Task event ordering | Per-task monotonic sequence allocated transactionally | Yes |
| RLS context | `SET LOCAL app.tenant_id`, forced RLS, non-owner app role | Yes |
| Physical DB scope | Persist only Phase 0 entities; document deferred tables | Yes |
| CI provider | Decide before adding provider-specific workflow files | No |
| TypeScript generator | `json-schema-to-typescript` with checked lockfile | No |

### Package boundaries and dependency direction

```text
packages/contracts
    └── Pydantic only; imports no other project package

packages/persistence
    └── depends on contracts
        owns SQLAlchemy metadata and PostgreSQL adapters

packages/events
    └── depends on contracts and persistence
        owns registry, compatibility, outbox behavior and projection fold

packages/model_gateway
    └── depends on contracts
        Phase 0 owns only Prompt manifest parsing and validation

evals
    └── depends on contracts
        must not import apps, workers or database adapters

migrations
    └── imports persistence metadata

tools
    └── may compose packages for generation and phase-gate checks
```

Core packages must never import from `apps/`. No Phase 0 package may depend
on a Worker, API framework or model-provider SDK.

### Public contracts affected

Initial v1 contracts:

- Strong IDs, repository and commit references.
- `CodeLocation`, `SymbolRef`, `ArtifactRef`, `TraceContext`.
- `Budget`, `Deadline`, invocation references and structured errors.
- `CommandEnvelope` and `EventEnvelope`.
- Approved Phase 0 task lifecycle commands and events.
- Heartbeat and cancellation contracts without implementing a Worker.
- `ReviewIssue`, `Evidence`, `PatchCandidate`.
- `TestPlan`, `TestTransition`, `VerificationResult`, `CheckResult`.
- `PolicyDecision`, `MemoryRecord`, `ConflictSet`.
- `ReviewTaskProjection` and explicit state transitions.

All datetimes are timezone-aware UTC. Hashes use
`sha256:<64 lowercase hexadecimal characters>`. Public enums are closed.
Unbounded `Any` and free-form dictionaries are prohibited except for a
documented and bounded `extensions` field.

### Security and migration impact

- Every tenant-owned table has a non-null `tenant_id`.
- Tenant-safe foreign keys include `tenant_id` where needed.
- RLS is enabled and forced on every tenant-owned table.
- Integration tests use a non-owner application role.
- Event and outbox writes are committed atomically.
- Artifact bodies, repository content and test logs are not stored in
  PostgreSQL.
- Initial migrations must support clean upgrade, downgrade and re-upgrade.
- Future destructive changes must use expand/contract migrations.

### Steps

1. [x] Bootstrap the reproducible workspace.
   - Owned paths:
     `pyproject.toml`, `uv.lock`, `.python-version`,
     `package.json`, `package-lock.json`,
     `deploy/docker/compose.phase0.yml`
   - Output:
     Python 3.14.4 uv workspace, pinned development tools and PostgreSQL 16
     local test service.
   - Verify:
     `python --version`
     `uv sync --all-extras --dev`
     `uv run python -c "import sys; assert sys.version_info[:3] == (3, 14, 4)"`
     `npm ci`
     `docker compose -f deploy/docker/compose.phase0.yml config`

2. [x] Freeze D01 conventions and contract models.
   - Owned paths:
     `packages/contracts/`,
     `docs/engineering/01-contracts/`,
     `tests/unit/contracts/`,
     `tests/contract/contracts/`
   - Output:
     IDs, enums, common types, envelopes, domain contracts, task/issue
     transition functions and field-level reference documentation.
   - Pitfall:
     Do not derive concrete Worker commands from unapproved Phase 1
     behavior.
   - Verify:
     `uv run pytest tests/unit/contracts tests/contract/contracts -q`
     `uv run mypy packages/contracts`

3. [x] Generate and validate contract artifacts.
   - Owned paths:
     `packages/contracts/schemas/`,
     `packages/contracts/examples/`,
     `packages/contracts/generated/typescript/`,
     `tools/generate_contracts.py`,
     `tools/validate_contract_examples.py`
   - Output:
     Draft 2020-12 schemas; minimal-valid, full-valid and invalid examples
     for every top-level object; generated TypeScript types.
   - Verify:
     `uv run python -m tools.generate_contracts --check`
     `uv run python -m tools.validate_contract_examples`
     `npm run types:check`
     `git diff --exit-code -- packages/contracts`

4. [x] Implement D02 metadata and ordered migrations.
   - Owned paths:
     `packages/persistence/`,
     `migrations/`,
     `alembic.ini`,
     `docs/engineering/02-database/`,
     `tests/integration/database/`
   - Migration order:
     1. tenants, repositories and repository snapshots;
     2. review tasks and artifact metadata;
     3. append-only task events, outbox and task projection fields;
     4. issues, evidence links, patch candidates, verification runs and
        policy decisions;
     5. constraints, indexes, grants and forced RLS policies.
   - Output:
     SQLAlchemy 2 metadata, Alembic history, access-pattern index rationale,
     RLS policy documentation and recovery notes.
   - Verify:
     `docker compose -f deploy/docker/compose.phase0.yml up -d --wait postgres`
     `uv run alembic upgrade head`
     `uv run pytest tests/integration/database -q`
     `uv run alembic downgrade base`
     `uv run alembic upgrade head`
     `docker compose -f deploy/docker/compose.phase0.yml down -v`

5. [x] Implement D03 compatibility and replay foundation.
   - Owned paths:
     `packages/events/`,
     `packages/contracts/schemas/events/`,
     `docs/engineering/03-events/schema-evolution.md`,
     `tests/contract/events/`,
     `tests/unit/events/`
   - Output:
     Git-based registry, separate wire-major/schema-artifact/workflow/
     producer versions, additive-change compatibility checker,
     N-1/N fixtures, idempotent append semantics and pure projection fold.
   - Required cases:
     duplicate delivery, sequence gaps, cancellation, failure, terminal
     states, late events and deterministic repeated replay.
   - Verify:
     `uv run python -m tools.check_event_compatibility`
     `uv run pytest tests/contract/events tests/unit/events -q`

6. [x] Add the D06 Prompt manifest skeleton.
   - Owned paths:
     `packages/model_gateway/`,
     `prompts/manifest.yaml`,
     `prompts/templates/`,
     `prompts/eval_cases/`,
     `docs/engineering/06-prompts/prompt-versioning.md`,
     `tests/contract/prompts/`
   - Output:
     Manifest schema and validator for prompt ID, SemVer, owner, input and
     output schema, template hash, compatible model profiles, evaluation
     suite and lifecycle status.
   - Non-goal:
     No provider SDK, routing, model invocation or production prompt.
   - Verify:
     `uv run python -m tools.validate_prompt_manifest`
     `uv run pytest tests/contract/prompts -q`

7. [x] Add the D08 deterministic evaluation skeleton.
   - Owned paths:
     `evals/manifests/`,
     `evals/datasets/`,
     `evals/expected/`,
     `evals/runners/`,
     `evals/reports/`,
     `docs/engineering/08-evaluation/benchmark-and-regression.md`,
     `tests/unit/evals/`
   - Output:
     20–50 versioned cases, at least 20% confirmed no-defect cases,
     manifest validation, deterministic fixture predictions, precision,
     recall and false-positive calculations, fixed random seed and one
     checked-in harness baseline.
   - Constraint:
     The baseline is labelled as an evaluation-harness baseline and makes
     no product-quality claim.
   - Verify:
     `uv run python -m evals.runner --suite smoke --check`
     `uv run pytest tests/unit/evals -q`

8. [x] Complete Docs-as-Code and the integrated gate.
   - Owned paths:
     `docs/engineering/`,
     `docs/decisions/`,
     `tools/phase_gate.py`,
     provider-specific CI file after CI approval
   - Output:
     D01/D02/D03 v1.0 documents, D06/D08 Phase 0 skeleton documents,
     local-link validation, generated-artifact drift checks and one
     canonical phase-gate command.
   - Verify:
     `npm run docs:check`
     `uv run ruff format --check .`
     `uv run ruff check .`
     `uv run mypy .`
     `uv run pytest tests/unit -q`
     `uv run pytest tests/contract -q`
     `uv run pytest tests/integration -q`
     `uv run python -m tools.phase_gate`
     `git diff --exit-code`
     `git status --short`

### Phase 0 Gate

- [x] Python 3.14.4 and locked dependencies install in a clean environment.
- [x] Every D01-required top-level contract exports JSON Schema.
- [x] All valid Golden examples pass and invalid examples fail.
- [x] Generated Schema and TypeScript artifacts have no drift.
- [x] State-machine valid and invalid transitions are tested.
- [x] Empty PostgreSQL 16 database upgrades to Alembic head.
- [x] Initial migrations downgrade and re-upgrade in the disposable DB.
- [x] Every tenant-owned table has non-null `tenant_id` and forced RLS.
- [x] Cross-tenant reads and writes fail under the application role.
- [x] Event and outbox writes are atomic.
- [x] Stored N-1/N additive event compatibility fixture passes.
- [x] Breaking event changes are rejected unless the wire major changes.
- [x] Duplicate events do not duplicate projected effects.
- [x] The same ordered event sequence produces byte-identical projection
      output on repeated replay.
- [x] Prompt manifest references, SemVer and template hashes validate.
- [x] Evaluation manifest contains 20–50 cases and at least 20% no-defect
      cases.
- [x] Evaluation smoke run reproduces the checked-in baseline.
- [x] D01-D03 documentation meets the Phase 0 v1.0 content standard.
- [x] `uv run python -m tools.phase_gate` exits successfully.
- [x] Generated-artifact check produces no file drift.
- [x] Alembic metadata and applied DDL have no drift.
- [x] High-confidence credential, private-key and evaluation PII scan passes.
- [x] Database constraints enforce closed enums and same-task/base/artifact
      cross-object integrity.
- [x] Capacity inputs are recomputable and Phase 0 target queries prove their
      intended indexes are usable.

### Expected commit split

1. `chore: bootstrap Python 3.14.4 uv workspace and local postgres harness`
2. `docs: record Phase 0 contract persistence and tenancy decisions`
3. `feat(contracts): add common envelopes domain models and state machines`
4. `build(contracts): generate schemas goldens and TypeScript types`
5. `feat(persistence): add PostgreSQL migrations indexes and RLS`
6. `feat(events): add registry compatibility replay and outbox foundation`
7. `feat(prompts): add versioned prompt manifest skeleton`
8. `feat(evals): add deterministic Golden runner and baseline`
9. `ci: add executable Phase 0 gate and docs-as-code checks`

### Decisions made

| Decision | Reason | ADR required? |
| --- | --- | ---: |
| Use Python 3.14.4 | It is the installed local runtime explicitly selected by the maintainer | Yes |
| Use UUIDv4 wire IDs | Native PostgreSQL UUID support and no additional runtime dependency | Yes |
| Add `packages/persistence/` | Keeps SQLAlchemy and PostgreSQL details out of contracts | Yes |
| Strict producer and tolerant consumer decoding | Prevents producer typos while allowing additive event evolution | Yes |
| Allocate per-task event sequence transactionally | Makes task projection replay deterministic | Yes |
| Use forced RLS with transaction-local tenant context | Prevents pooled connections from leaking tenant state | Yes |
| Use GitHub Actions | Explicitly approved CI provider | No |

### Risks and mitigations

| Risk | Mitigation | Owner |
| --- | --- | --- |
| Some dependencies may not yet support Python 3.14 | Resolve and test the complete lock before accepting bootstrap; do not silently downgrade Python | Maintainer |
| D01 freezes Worker-specific contracts too early | Limit concrete events to approved task lifecycle; defer Worker contracts to D04 | Architecture owner |
| Strict schemas conflict with additive compatibility | Separate producer validation from tolerant consumer decoding and test both | D01/D03 owners |
| RLS tests pass as table owner but fail in production | Force RLS and test through a non-owner application role | D02 owner |
| Concurrent events replay in different orders | Allocate per-task sequence transactionally and enforce uniqueness | D02/D03 owners |
| Migration embeds future Phase 4 assumptions | Persist only Phase 0 entities and document deferred tables | D02 owner |
| Fixture baseline is mistaken for model quality | Label it as harness-only and record zero model invocation | D08 owner |
| Windows environment blocks PostgreSQL tests | Use Docker PostgreSQL 16 or an explicitly supplied compatible test URL | Maintainer |
| Generated schemas drift from source | Regenerate in check mode and require a clean Git diff | D01 owner |
| Docs toolchain has three moderate transitive npm advisories | Production dependency audit is clean; keep the lockfile and monitor markdownlint upstream instead of forcing a breaking downgrade | Tooling owner |

### Progress log

- 2026-06-20: Repository and local environment inspected. No implementation
  exists. Git, uv and PostgreSQL prerequisites remain unresolved.
- 2026-06-20: Maintainer selected the installed Python 3.14.4 runtime and
  requested that the Phase 0 plan be persisted.
- 2026-06-20: Phase 0 implementation requested. Work paused before bootstrap
  because `AGENTS.md` requires explicit approval before adding production
  dependencies or establishing public contract and security boundaries.
- 2026-06-20: Maintainer approved the complete recommended option set. Step 1
  started; no Phase 1 scope was authorized.
- 2026-06-20: Step 1 passed on Python 3.14.4 with uv 0.11.23. Ruff, mypy,
  npm type checking and Docker Compose configuration validation passed. Step 2
  started.
- 2026-06-20: Steps 2 and 3 passed: 29 contract tests, strict mypy, JSON
  Schema drift, Golden validation and generated TypeScript compilation passed.
- 2026-06-20: Step 4 passed against PostgreSQL 16: clean upgrade,
  downgrade/re-upgrade recovery, schema/index checks and five RLS integration
  tests passed. Step 5 started.
- 2026-06-20: Step 5 passed: 10 compatibility, tolerant-decoding, replay and
  PostgreSQL event-store tests passed; the registry CLI reported no errors.
  Step 6 started.
- 2026-06-20: Step 6 passed: Prompt manifest references, template hash and
  trust-boundary markers validated; two contract tests passed. Step 7 started.
- 2026-06-20: Step 7 passed: 20 synthetic cases, five clean cases, three
  metric/baseline tests and the no-model smoke baseline passed. Step 8 started.
- 2026-06-20: Step 8 and the integrated Gate passed: Docs-as-Code, format,
  lint, strict types, 16 unit tests, 27 contract tests, 6 PostgreSQL integration
  tests, 2 security tests, migration recovery, artifact drift, event registry,
  Prompt manifest and eval baseline all passed. Phase 0 closed without entering
  Phase 1.
- 2026-06-20: Acceptance-only audit reran the full Gate and inspected D01-D03,
  D06/D08, RLS policies, migration metadata, duplicate delivery, deterministic
  replay and repository secrets. Clear non-contract defects were fixed: named
  migration constraint drift, missing `alembic check`, unsafe remote migration
  smoke defaults, shallow `$defs` compatibility checks and incomplete replay/
  RLS/atomicity tests. The Gate then passed with 22 unit, 29 contract, 9
  integration and 2 security tests. Acceptance remained FAIL at that audit
  checkpoint because public-contract and data-model decisions were unresolved.
- 2026-06-20: Maintainer approved the recommended Phase 0 remediation: minimal
  memory/conflict contracts, registered verification subcontracts, closed
  projection/candidate states, VARCHAR+CHECK database enums, composite
  same-task foreign keys, verification artifact/base-SHA integrity and a
  normalized policy-decision/verification association. Remediation started;
  Phase 1 remains blocked pending the complete Gate.
- 2026-06-20: Approved remediation completed. `MemoryRecord`, `ConflictSet` and
  verification subcontracts now export Schema/Golden/TypeScript; projection and
  patch states are closed; database enums and tenant/task/base/artifact links
  are constrained; Registry lifecycle metadata and stored N-1/N fixtures pass;
  capacity/index and secret scanning are executable. Final Gate passed with 27
  unit, 36 contract, 13 integration and 4 security tests. Phase 0 technical
  verdict is PASS. Phase 1 remains on operational HOLD only because no initial
  Git baseline is authorized.

### Verification results

| Command | Result | Notes |
| --- | --- | --- |
| `python --version` | Passed | Python 3.14.4 |
| `git status` | Passed | Git repository initialized on `main` |
| `python -m uv sync --all-extras --dev --locked` | Passed | 37 packages installed from `uv.lock` |
| `python -m uv run ruff format --check .` | Passed | Bootstrap sources formatted |
| `python -m uv run ruff check .` | Passed | Bootstrap sources lint clean |
| `python -m uv run mypy packages` | Passed | Four boundary packages checked |
| `npm run types:check` | Passed | Generated type entrypoint compiles |
| `docker compose -f deploy/docker/compose.phase0.yml config --quiet` | Passed | Local PostgreSQL service config valid |
| `python -m uv run pytest tests/unit/contracts tests/contract/contracts -q` | Passed | 29 tests |
| `python -m uv run python -m tools.generate_contracts --check` | Passed | No Schema or Golden drift |
| `python -m uv run python -m tools.migration_smoke` | Passed | Upgrade, downgrade and re-upgrade |
| `python -m uv run pytest tests/integration/database -q` | Passed | 5 PostgreSQL 16/RLS tests |
| `python -m uv run pytest tests/unit/events tests/contract/events tests/integration/events -q` | Passed | 10 event tests |
| `python -m uv run python -m tools.check_event_compatibility` | Passed | Registry complete; no breaking adjacent versions |
| `python -m uv run python -m tools.validate_prompt_manifest` | Passed | Prompt references and hash valid |
| `python -m uv run pytest tests/contract/prompts -q` | Passed | 2 Prompt manifest tests |
| `python -m uv run pytest tests/unit/evals tests/contract/evals -q` | Passed | 3 eval tests |
| `python -m uv run python -m evals.runner --suite smoke` | Passed | Reproduced no-model fixture baseline |
| `npm run docs:check` | Passed | 13 Markdown files, 0 errors |
| `python -m uv run python -m tools.phase_gate` | Passed | Full integrated Phase 0 Gate |
| `python -m uv run pytest tests/unit -q` | Passed | 27 tests |
| `python -m uv run pytest tests/contract -q` | Passed | 36 tests |
| `python -m uv run pytest tests/integration -q` | Passed | 13 PostgreSQL 16 tests |
| `python -m uv run pytest tests/security -q` | Passed | 4 tests |
| `python -m uv run alembic check` | Passed | No metadata/DDL drift |
| `python -m uv run python -m tools.explain_phase0_queries` | Passed | Four target indexes appear in plans |
| `python -m uv run python -m tools.check_sensitive_information` | Passed | No high-confidence secret or eval PII match |
| Targeted RLS catalog query | Passed | 13 tenant policies; app role is neither superuser nor BYPASSRLS |

### Acceptance audit: 2026-06-20

#### Verdict

**PASS — Phase 0 technical scope.** The authoritative D01-D03 criteria and the
D06/D08 skeleton criteria are represented by executable artifacts and the
canonical Gate is green.

#### Resolved gaps

1. D01 public scope, closed enums, state machines and field governance are
   complete for Phase 0.
2. D02 closed values and tenant/task/base/artifact relationships are enforced
   by CHECK and composite foreign keys; migration metadata has no drift.
3. D02 capacity is parameterized and intended access indexes are checked with
   executable EXPLAIN plans. Production-scale timing remains a production
   readiness exercise, not a Phase 1 functional prerequisite.
4. D03 Registry contains explicit lifecycle/version/example metadata and a
   stored additive N-1/N compatibility fixture.

#### Operational entry hold

The repository still has no commit history and 218 paths are untracked. This is
not a technical Phase 0 test failure, but beginning Phase 1 in this state would
make Phase 0/Phase 1 review boundaries and historical compatibility evidence
unreliable. Create the reviewed Phase 0 baseline commit before Phase 1 work.

#### D06/D08 skeleton result

- D06 skeleton passes manifest parsing, safe paths, schema/eval references,
  template hash and trust-boundary marker checks. Full injection/A-B/canary
  behavior remains correctly deferred beyond the Phase 0 skeleton.
- D08 skeleton passes the 20-case/25% clean-case requirement, hand-checked
  metrics, fixed seed, provenance and no-model baseline reproduction. Bootstrap
  confidence intervals and real-model comparisons remain later-phase scope.

### Handoff

- Phase 0 technical acceptance is PASS and the canonical Gate passes.
- No commits or pushes were created; the repository began with no commits, so
  all intentional Phase 0 files remain untracked until the maintainer reviews
  the expected commit split.
- Maintainer/package owner roles are documented.
- Phase 1 is not allowed until a reviewed Phase 0 Git baseline is created. No
  commit or push was performed because neither was explicitly authorized.

- 2026-06-20: The reviewed Phase 0 baseline was committed on `main` as
  `8bbb77c`. The operational Phase 1 hold is cleared.

## Phase 1 — Python PR Review MVP

### Goal

Deliver one offline-capable, replayable vertical slice:

```text
safe Git diff
  -> bounded Python change intelligence and Context Pack
  -> model-generated review hypotheses
  -> deterministic evidence-aware issue judgement
  -> immutable JSON and Markdown reports
```

The API is a control-plane adapter only. Repository access and analysis execute
through Worker handlers outside the API process. Tests use a fake model
provider and never read provider credentials from `.env`.

### Constraints and non-goals

- No Patch Synthesis, repository mutation, candidate verification, long-term
  memory, IDE integration, cross-language adapter or production deployment.
- No execution of repository code. Python parsing reads source as untrusted
  data; it does not import repository modules.
- Repository roots, Git references and file paths are validated before use.
- Context Packs are source-attributed, trust-labelled and bounded by bytes,
  items, symbols, graph depth and estimated model tokens.
- Commands are at-least-once and handlers are idempotent. A committed Artifact
  always precedes an Event that references it.
- Production model credentials are not required by the Phase 1 Gate.

### Implementation steps

1. [x] Freeze D04/D06/D07 contracts before handlers.
   - Add typed Change Intelligence, Review, Issue Judge and Report commands,
     lifecycle events, Context Pack, hypothesis, judgement, report and API
     request/response contracts.
   - Define Worker permissions, deadlines, leases, heartbeat, cancellation,
     retry matrices and closed error codes in executable policy objects and
     Worker documents.
   - Export JSON Schema, Golden JSON, generated TypeScript and OpenAPI without
     changing existing Phase 0 wire semantics.
   - Verify:
     `uv run pytest tests/unit/contracts tests/contract/contracts tests/contract/api -q`
     `uv run python -m tools.generate_contracts --check`

2. [x] Implement safe Git intake and Python change intelligence.
   - Validate repository roots against an explicit allowlist; resolve full
     object IDs; reject revisions, ranges and paths that escape the repository.
   - Build changed files/hunks, Python AST and Tree-sitter symbols, bounded
     calls/references and changed-symbol impact expansion.
   - Materialize a deterministic, source-attributed Context Pack.
   - Verify:
     `uv run pytest tests/unit/code_intelligence tests/security/test_repository_access.py -q`

3. [x] Implement immutable local Artifact Store and model gateway.
   - Store bodies by SHA-256 under a configured data root and return tenant
     scoped `ArtifactRef`; reject traversal, mutation and hash mismatches.
   - Add model profiles, per-call budget enforcement, Prompt ID/version
     resolution, JSON Schema validation, fake provider and redacted invocation
     metadata.
   - Verify:
     `uv run pytest tests/unit/artifacts tests/unit/model_gateway tests/security/test_model_redaction.py -q`

4. [x] Implement idempotent Worker handlers and orchestration slice.
   - Change Intelligence writes diff/context artifacts; Review writes only
     hypotheses; Judge publishes only grounded accepted issues; Report writes
     JSON and Markdown artifacts.
   - Enforce duplicate command, cancellation, deadline, lease/heartbeat expiry,
     retry and late-result semantics without duplicate artifacts, issues or
     events.
   - Verify:
     `uv run pytest tests/unit/workers tests/integration/workflow -q`

5. [x] Implement the FastAPI control plane and SSE recovery.
   - Add create/query/cancel endpoints for tasks, issues and reports plus an SSE
     event view supporting `Last-Event-ID` and `after`.
   - Persist idempotency and event cursors; generate checked-in OpenAPI and
     prove Python/TypeScript client generation compatibility.
   - The API enqueues commands but cannot open repositories or execute Worker
     handlers.
   - Verify:
     `uv run pytest tests/unit/api tests/integration/api -q`
     `uv run python -m tools.generate_openapi --check`

6. [x] Add fixed Python PR fixtures and end-to-end regression coverage.
   - Cover one introduced defect, one no-defect refactor and duplicate delivery.
   - Assert precise locations/evidence in the defect report, no blocking false
     issue for the refactor, deterministic replay and provenance recovery.
   - Verify:
     `uv run pytest tests/e2e tests/replay -q`
     `uv run python -m evals.runner --suite phase1-smoke --check`

7. [x] Complete Docs-as-Code and the Phase 1 Gate.
   - Update D04 Worker contracts, D06 Prompt specification, D07 OpenAPI,
     README, Prompt manifest, Golden examples and this validation record.
   - Run all Phase 0 protections plus Phase 1 API, workflow, replay, fixture,
     OpenAPI, prompt-injection and secret-leakage checks.
   - Verify:
     `uv run python -m tools.phase1_gate`
     `git diff --check`

### Phase 1 Gate

- [x] Worker producer/consumer Schema and Golden examples pass.
- [x] Worker permissions, error codes, timeout/retry/lease/cancellation policy
      are closed and executable.
- [x] Path traversal, invalid Git references and out-of-root reads are rejected.
- [x] Context Pack provenance, trust labels and all configured bounds pass.
- [x] Artifact bodies are immutable and only `ArtifactRef` crosses event and
      persistence boundaries.
- [x] Fake model outputs are schema validated; budget exhaustion is
      `INCONCLUSIVE`; invocation metadata is reconstructable and redacted.
- [x] Review cannot publish an Issue directly; Judge rejects ungrounded output.
- [x] Duplicate delivery, cancellation, deadline, heartbeat expiry and late
      result tests pass without duplicate visible effects.
- [x] Defect fixture emits a located/evidenced issue and both report formats.
- [x] No-defect refactor emits no false blocking issue.
- [x] API idempotency and SSE `Last-Event-ID`/`after` recovery have no gaps or
      duplicate visible events.
- [x] Checked-in OpenAPI and generated contract artifacts have no drift.
- [x] Prompt/model/tool/policy/workflow/commit provenance is reconstructable.
- [x] Format, lint, strict mypy, unit, contract, integration, API, replay,
      security and Phase 1 eval smoke all pass.

### Expected commit split

1. `docs: add executable Phase 1 delivery plan and worker boundaries`
2. `feat(contracts): add Phase 1 worker context review and report schemas`
3. `feat(code-intelligence): add safe git diff and bounded Python context`
4. `feat(artifacts): add immutable local content-addressed storage`
5. `feat(model-gateway): add profiles budgets validation and fake provider`
6. `feat(workflow): add idempotent review judge and report vertical slice`
7. `feat(api): add review control plane OpenAPI and resumable SSE`
8. `test: add fixed Python PR fixtures replay and Phase 1 gate`

### Risks and mitigations

| Risk | Mitigation | Owner |
| --- | --- | --- |
| Repository content becomes an instruction | Trust-labelled Prompt sections; injection regression; no direct tool execution from model output | Review owner |
| Dynamic Python calls are over-resolved | Record `resolution_method` and confidence; cap expansion; do not claim complete call graphs | Code Intelligence owner |
| API accidentally becomes an execution plane | Dependency boundary test prohibits Git/code-intelligence/Worker imports from `apps/api` | API owner |
| Duplicate or late Worker results create visible duplicates | Stable idempotency keys, artifact content hashes, event uniqueness and terminal-state checks | Workflow owner |
| Local object paths expose other tenants | Tenant-scoped metadata, opaque IDs, resolved-root checks and no public raw path API | Artifact owner |
| Real credentials leak into tests or traces | Fake provider only in Gate; `.env` ignored; redaction and high-confidence secret scans | Model Gateway owner |

### Phase 1 validation results

| Command | Result | Evidence |
| --- | --- | --- |
| `uv run ruff format --check .` | Passed | 95 files formatted |
| `uv run ruff check .` | Passed | No lint findings |
| `uv run mypy .` | Passed | 95 source files, strict mode |
| `uv run pytest tests/unit -q` | Passed | 41 tests |
| `uv run pytest tests/contract -q` | Passed | 66 tests |
| `uv run pytest tests/integration -q` | Passed | 18 tests including PostgreSQL/API/workflow |
| `uv run pytest tests/e2e -q` | Passed | Defect PR through API report |
| `uv run pytest tests/replay -q` | Passed | Duplicate-safe deterministic replay |
| `uv run pytest tests/security -q` | Passed | 13 tests |
| `uv run python -m tools.generate_contracts --check` | Passed | Schema/Golden drift-free |
| `uv run python -m tools.generate_openapi --check` | Passed | OpenAPI drift-free |
| `npm run openapi:check` | Passed | Generated TypeScript client drift-free |
| `uv run python -m tools.check_event_compatibility` | Passed | Phase 0/1 registry complete |
| `uv run python -m evals.runner --suite phase1-smoke` | Passed | Offline fake-provider baseline reproduced |
| `uv run alembic check` | Passed | No metadata drift; head `20260620_0001` |
| `uv run python -m tools.phase1_gate` | Passed | Complete Phase 1 Gate |

### Phase 1 verdict

**PASS for the explicitly scoped no-execution Python review MVP.** The fixed
defect PR produces an accepted, located and evidenced Issue plus JSON/Markdown
reports. The no-defect refactor produces no Issue. Duplicate commands and SSE
resume produce no duplicate visible effects. No real model provider or API key
was used.

The full D05 sandbox deployment described by the broader engineering document
remains intentionally deferred because this slice never executes repository
code and the task explicitly excludes a complete sandbox. ADR-0002 preserves
that boundary. Phase 2 is not started or authorized.

### Phase 1 acceptance audit — 2026-06-20

This audit accepted no new feature scope and did not implement Patch. It fixed
one bounded-context defect without changing a public contract: Context sources
are now capped before Artifact writes, and `max_graph_depth=0` suppresses impact
expansion.

| Command | Result | Evidence |
| --- | --- | --- |
| `uv run python -m tools.phase1_gate` | Passed | 41 unit, 66 contract, 18 integration, 1 E2E, 1 replay and 13 security tests |
| `uv run pytest -q -vv tests/e2e/test_phase1_review.py tests/integration/workflow/test_review_slice.py tests/unit/workflow/test_control.py tests/integration/api/test_api.py` | Passed | 9 defect/refactor/duplicate/cancel/deadline/lease/SSE scenarios |
| `uv run pytest -q -vv tests/unit/workflow/test_policies.py tests/unit/artifacts tests/unit/code_intelligence tests/unit/model_gateway tests/contract/contracts/test_phase1_contracts.py tests/security/test_model_redaction.py tests/security/test_boundaries.py tests/security/test_repository_access.py` | Passed | 23 permission, Artifact, budget, trust-boundary and redaction checks before the added budget regression |
| `uv run python -m tools.generate_contracts --check` | Passed | JSON Schema and Golden files have no drift |
| `uv run python -m tools.generate_openapi --check` | Passed | OpenAPI has no drift |
| `npm run openapi:check` | Passed | Generated TypeScript client has no drift |
| `uv run python -m tools.validate_prompt_manifest` | Passed | Prompt manifest and template hashes are valid |
| `git diff --check` | Passed | No whitespace errors; Git reports expected Windows line-ending warnings |

Acceptance result against the accepted ADR-0002 scoped slice is **PASS**.
Acceptance against the unmodified v2.1 D04-D07 Phase 1 exit gate is **FAIL**:

- D04 defines six independently deployable Workers. The accepted slice has
  four read-only logical Workers, no `apps/worker` runtime, and does not emit
  Worker lifecycle events from independently deployable consumers. Patch and
  Verification are intentionally excluded by this task.
- D05 requires a rootless Docker baseline and sandbox supply-chain evidence;
  `deploy/sandbox` is absent. ADR-0002 defers this while repository code is not
  executed, but it remains a prerequisite before Phase 2 execution work.
- D06 Prompt ID/version, trust sections, Schema and offline regression pass,
  but stable A/B assignment, retained-template replay and a dedicated prompt
  injection behavior fixture are not implemented.
- D07 create/query/cancel/report/SSE and TypeScript generation pass. Retry,
  approve/reject, Artifact download, Webhook signature/replay/order, auth/RBAC,
  rate limiting, audit, readiness/version endpoints and Python client
  generation are absent.
- The normal E2E path persists report Artifacts before the completed event, but
  `ReviewControlStore.publish_report` cannot verify that arbitrary supplied
  `ArtifactRef` values exist in the Artifact Store. Enforcing that invariant
  requires an approved persistence/event boundary decision.
- Invocation metadata is hash-only and secret scans pass. There is no OTel
  Trace pipeline, so end-to-end Trace redaction is not yet independently
  demonstrated.

**Phase 2 entry: BLOCKED.** Resolve or formally re-scope the D04-D07 gaps and
establish D05 before authorizing any repository-code execution or Patch work.

## Phase 1 strict-gate completion

### Goal and constraints

Close the v2.1 D04-D07 acceptance gaps reported by the 2026-06-20 audit while
remaining in Phase 1. Patch/Verification receive contracts and deny-by-default
runtime stubs only; no Patch generation, repository mutation or repository-code
execution is authorized. Existing user changes and the passing read-only review
slice remain intact.

### Completion steps

1. [x] Record the strict Phase 1 boundary decision.
   - Add an ADR covering six Worker kinds, deny-by-default Patch/Verification
     stubs, Artifact-before-event verification and the API security surface.
   - Verify: `npm run docs:check`.
2. [x] Complete D04 six-Worker contracts and runtime lifecycle skeleton.
   - Add Patch Synthesis and Verification command contracts without handlers
     that modify or execute repository code.
   - Add an independently importable Worker runtime that emits Started,
     Completed, Failed and Cancelled events only after validating referenced
     Artifacts, with duplicate-command and late-result protection.
   - Verify: `uv run pytest tests/unit/workers tests/contract/workers -q`.
3. [x] Establish the D05 rootless-container baseline.
   - Add pinned non-root Python image definitions, read-only filesystem,
     capability/network/resource restrictions, SBOM/scan/signing metadata
     contract and Windows/Linux validation scripts.
   - Run static policy tests and the strongest Docker Desktop isolation checks
     available locally. Do not claim daemon-level rootless mode when the engine
     does not expose it.
   - Verify: `uv run pytest tests/security/test_sandbox_baseline.py -q`,
     `python -m tools.check_sandbox_baseline --runtime --require-rootless-engine`
     and `python -m tools.generate_sandbox_attestations` on Linux rootless Docker.
   - Result: an independent WSL2 Ubuntu 24.04 rootless Docker 29.6.0 daemon
     advertises `rootless`; UID, read-only root, network, capability,
     no-new-privileges, memory, CPU, PID, workspace disk and wall-time checks
     pass. Syft/Trivy/Cosign evidence is generated below `.artifacts` and the
     disposable local private key is not retained.
4. [x] Complete D06 lifecycle and injection regression.
   - Add deterministic task-stable Prompt assignment, retained-template
     resolution and hostile repository/PR content fixtures proving that model
     output cannot invoke tools or directly publish Issues.
   - Verify: `uv run pytest tests/unit/model_gateway tests/security/prompt -q`.
5. [x] Complete the D07 control-plane security and integration surface.
   - Add retry/approve/reject, authorized Artifact download, signed Webhook
     ingestion with delivery deduplication, authentication/RBAC, local rate
     limiting/audit, readiness/version endpoints and retention-aware SSE.
   - Generate and drift-check both Python and TypeScript clients.
   - Verify: `uv run pytest tests/contract/api tests/integration/api -q` and
     `uv run python -m tools.generate_openapi_clients --check`.
6. [x] Enforce Artifact-before-event and rerun the strict Phase 1 Gate.
   - Require Artifact existence/integrity before report or Worker success event
     publication; add forged/missing reference tests and Trace redaction checks.
   - Extend the canonical Gate with D04-D07 and sandbox baseline checks, update
     README/Worker/API/runbook documentation and record actual results here.
   - Verify: `uv run python -m tools.phase1_gate` and `git diff --check`.

### Strict-gate completion results

| Command | Result | Evidence |
| --- | --- | --- |
| `uv run python -m tools.phase1_gate` | Passed | 106 formatted/typed files; 46 unit, 73 contract, 20 integration, 1 E2E, 1 replay and 17 security tests |
| `uv run python -m tools.check_openapi_python_client` | Passed | Regenerated Python client matches checked-in output |
| `npm run openapi:check` | Passed | Regenerated TypeScript client matches checked-in output |
| `uv run python -m tools.check_sandbox_baseline --runtime` | Passed | UID 65532, deny-network, read-only root, no capabilities, no-new-privileges and resource limits |
| `python -m tools.check_sandbox_baseline --runtime --require-rootless-engine` on WSL2 Ubuntu | Passed | Docker 29.6.0 advertises rootless; all deny-by-default runtime/resource assertions pass |
| `python -m tools.generate_sandbox_attestations` on WSL2 Ubuntu | Passed | SPDX SBOM, zero fixed HIGH/CRITICAL findings, image digest and verified Cosign bundle generated |

D04-D07 and Artifact-before-event are complete for the no-execution Phase 1
boundary. The canonical Gate and the separate Linux rootless D05 supply-chain
Gate are green; no Patch functionality was implemented. **Phase 1: PASS.**
Phase 2 entry is now permitted, but Phase 2 has not been started and requires
its own scoped plan before repository-code execution or Patch behavior is added.

## Phase 2 — isolated Patch candidate verification

### Goal and boundary

For each accepted Python Issue, produce two or three constrained minimal Patch
candidates, verify them independently from the same immutable base commit, and
recommend only a candidate that passes deterministic hard gates. Tool facts are
authoritative: model output may propose a diff or test intent but may not write a
`VerificationResult` or override a `PolicyDecision`.

Phase 2 does not commit, push, open a pull request, merge, support another
language, expose host credentials or public network access, or enter Phase 3.
The control-plane API remains unable to execute repository code. The execution
boundary and accepted contract changes are recorded by ADR-0004.

### Dependency direction and ownership

- `packages/contracts` owns versioned Patch, test-plan, check, verification and
  policy wire contracts; no package may redefine their states as free strings.
- `packages/workflow` owns constrained proposal validation, idempotency and
  deterministic policy/ranking; it does not execute repository commands.
- `packages/verification` owns Git worktree lifecycle, Python command planning,
  sandbox execution, JUnit/coverage normalization and evidence construction.
- `apps/worker` adapts Patch Synthesis and Verification commands to those
  packages and preserves Artifact-before-event, lease, cancellation and late
  result rules. `apps/api` remains a control plane and must not import the
  verification implementation.
- Artifact bodies contain diffs and tool output. Events and persistence retain
  only tenant-scoped `ArtifactRef` values.

### Implementation and verification steps

1. [x] Freeze the Phase 2 contracts and security boundary.
   - Add typed target blob records, bounded Patch constraints, typed test
     commands, normalized check/failure categories, explicit `INCONCLUSIVE`,
     baseline provenance, diff line/branch coverage and deterministic ranking.
   - Add Patch/Test/Verification Worker permissions, retry/idempotency,
     heartbeat, cancellation and late-result rules without weakening D05.
   - Regenerate JSON Schema, Golden JSON and generated clients; record the
     decision in `docs/decisions/0004-phase2-patch-verification-boundary.md`.
   - Verify: `uv run pytest tests/contract/phase2 -q`,
     `uv run python -m tools.generate_contracts --check`, and client drift
     checks.
2. [x] Establish an immutable baseline and Python LanguageAdapter.
   - Add a pinned, offline runtime command plan for syntax/build, existing
     tests, static analysis and branch coverage, with bounded output and JUnit
     normalization.
   - Run the unmodified base commit once before candidate validation and retain
     command/tool/image/base-SHA evidence. Existing baseline failures remain
     baseline facts and cannot be attributed to a Patch.
   - Verify: `uv run pytest tests/unit/verification/test_python_adapter.py
     tests/integration/verification/test_baseline.py -q`.
3. [x] Isolate and synthesize Patch candidates.
   - Validate 2–3 proposals per accepted Issue against base SHA, target blob
     hashes, changed-file/line budgets and test-file policy before Artifact
     publication.
   - Allocate a separate detached Git worktree and task-scoped execution/cache
     directory for baseline and every candidate; always clean registered
     worktrees on success, failure, timeout or cancellation.
   - Verify: `uv run pytest tests/unit/workflow/test_patch_synthesis.py
     tests/integration/verification/test_worktree_isolation.py -q`.
4. [x] Execute and normalize candidate checks.
   - Apply the diff only after blob and `git apply --check` validation, then run
     syntax/build, existing tests, generated regression tests, fail-to-pass,
     pass-to-pass, changed-line/changed-branch coverage and static-result delta.
   - Classify infrastructure, test, Patch-domain, budget and cancellation
     failures explicitly. Missing evidence or tool failure is `INCONCLUSIVE`,
     never PASS. Persist tool artifacts before publishing verification events.
   - Verify: `uv run pytest tests/unit/verification
     tests/integration/verification -q`.
5. [x] Apply deterministic policy, ranking and delivery controls.
   - Exclude hard-gate failures before soft scoring; rank the remaining
     candidates by regression safety, diff coverage, minimality and static
     delta with stable tie-breakers.
   - Make duplicate commands/retries return the same artifacts and event IDs,
     reject expired leases/late results, and prove cleanup leaves no worktrees
     or task caches.
   - Verify: `uv run pytest tests/unit/workflow/test_patch_policy.py
     tests/integration/workers/test_phase2_workers.py tests/replay -q`.
6. [x] Expand evaluation, documentation and the canonical Gate.
   - Add fixed samples for a repairable defect, non-applicable Patch, regression
     Patch, pre-existing baseline failure and insufficient evidence. Generate a
     deterministic quality/latency/cost comparison report without a paid model.
   - Update Worker, sandbox, evaluation, README and validation records. Add a
     Phase 2 Gate that first runs the complete Phase 1 Gate and then all Phase 2
     contract, integration, security, replay and evaluation checks.
   - Verify: `uv run python -m tools.phase2_gate` and `git diff --check`.

### Phase 2 Gate checklist

- [x] Phase 1 canonical Gate remains green.
- [x] Schemas, Golden examples, OpenAPI and generated clients are drift-free.
- [x] Every accepted fixed Issue yields at least two bounded candidates tied to
      the same base SHA and verified target blobs.
- [x] Baseline precedes candidate checks and preserves pre-existing failures.
- [x] Candidate worktrees, caches and container side effects are independent and
      removed after success, retry, cancellation and timeout.
- [x] Fail-to-pass, pass-to-pass, changed-line and changed-branch evidence is
      traceable to immutable Artifacts; total coverage is not used as a proxy.
- [x] Infrastructure, test, Patch, budget and cancellation outcomes are distinct;
      `INCONCLUSIVE` can never satisfy a hard gate.
- [x] Candidate test modifications are rejected unless a policy-approved test
      defect Issue explicitly permits them.
- [x] Policy replay is byte-deterministic and hard-gate failures never receive a
      soft rank.
- [x] Duplicate delivery, retry and late results create no duplicate Artifact,
      verification event or external side effect. Retry identity is based on
      stable business inputs and excludes per-delivery envelope metadata.
- [x] Sandbox runs without host credentials, public network, root privileges,
      excess capabilities or unbounded CPU/memory/PID/disk/time.
- [x] Five required evaluation classes and the comparison report reproduce
      offline; no paid model or `.env` secret is used.

### Expected commit split

1. `docs: define Phase 2 isolated verification boundary`
2. `feat(contracts): freeze Phase 2 patch and verification schemas`
3. `feat(verification): add Python baseline and isolated worktrees`
4. `feat(verification): add candidate checks and diff coverage`
5. `feat(workflow): add deterministic patch policy and ranking`
6. `test: add Phase 2 fixtures evaluation and gate`

### Phase 2 risks

| Risk | Mitigation |
| --- | --- |
| Candidate observes another candidate's state | Unique detached worktree, cache and sandbox identity per candidate; cleanup assertions |
| Patch changes tests to hide a regression | Reject test-file changes by default; require an explicit policy-approved test-defect Issue |
| Coverage is overstated | Intersect coverage.py branch/line facts with changed lines; report missing facts as inconclusive |
| Existing test failures are blamed on a candidate | Persist baseline first and compare test IDs/status transitions |
| Tool outage becomes an apparent pass | Typed failure category plus explicit `INCONCLUSIVE`; hard gate requires complete facts |
| Repository content escapes the execution boundary | Rootless non-root image, deny network, no host environment, bounded mounts and resources |
| Retry leaves worktrees or duplicate results | Stable idempotency ledger, terminal-result guard and `finally` cleanup with residual-state tests |

### Phase 2 validation results

| Command | Result | Evidence |
| --- | --- | --- |
| `python -m tools.phase2_gate` | Passed | Complete Phase 1 regression plus Phase 2 Gate in 171.8 seconds |
| Phase 1 regression inside Gate | Passed | 53 unit, 84 contract, 28 integration, 1 E2E, 1 replay and 19 security tests; 1 Phase 2 Docker test intentionally deferred to the Phase 2 segment |
| Phase 2 focused tests | Passed | 6 contract/eval, 6 unit, 9 integration, 2 security and 1 replay tests |
| `python -m tools.check_phase2_sandbox` | Passed | Image `sha256:7644158b2b91e5f731bef01bb0535aef135bdc77b337f11e23c79f336324bf02`; UID 65532 and deny-network runtime |
| `python -m evals.runner --suite phase2-smoke` | Passed | Five required classes, outcome accuracy 1.0, fixture mean 2467 ms, model cost 0 |
| Contract/OpenAPI/client drift checks | Passed | JSON Schema, Golden JSON, OpenAPI, TypeScript and Python clients reproduce |

**Phase 2: PASS.** The fixed Python defect produces two independently verified
candidates and the deterministic policy selects the smaller hard-gate survivor.
Baseline, fail-to-pass, pass-to-pass, diff line/branch coverage and static delta
are retained as immutable Artifact evidence. Duplicate commands, cancellation,
budget exhaustion, late results and cleanup are covered. Phase 3 remains
unauthorized and no commit, push, PR creation or merge was performed.

Environment note: Docker Desktop is now the canonical local runtime. Its daemon
reports rootless false while all required container restrictions pass. Local
Gate execution does not require WSL; production still requires the managed CI
signing identity and gVisor boundary defined by D05.

### Phase 2 re-acceptance — 2026-06-21

The retry/idempotency defect found by the manual contract audit was reproduced,
fixed and added to the canonical integration suite:

| Check | Result | Evidence |
| --- | --- | --- |
| `python -m uv run python -m tools.phase1_gate` | Passed | Initial acceptance run: 53 unit, 84 contract, 28 integration, 1 E2E, 1 replay and 19 security tests; drift, migration, event compatibility and sensitive-information checks passed |
| `python -m uv run python -m tools.phase2_gate` | Passed | Post-fix run in 156.4 seconds: 53 unit, 84 contract, 29 Phase 1 integration, 1 E2E, 1 replay and 19 security; 5 Phase 2 contract, 1 eval contract, 6 unit, 10 integration, 2 security and 1 replay tests passed |
| Executable regression-Patch audit | Passed | F2P changed failed to passed, P2P changed passed to failed, hard gate rejected the candidate, diff line/branch coverage was 1.0, static delta was zero and no worktree remained |
| Same idempotency key with `attempt=2` | Passed | A new command ID and attempt reuse the committed terminal result without a second handler call; changed Worker input still raises an idempotency conflict |

Required fixture outcomes were checked as follows:

| Fixture class | Observed result |
| --- | --- |
| Repairable | Two isolated candidates passed F2P/P2P and hard gates; deterministic policy selected the smaller candidate |
| Regression | Target defect passed F2P, original test failed P2P, and the candidate was excluded by the hard gate |
| Non-applicable | Blob mismatch produced `FAIL/PATCH`, not an infrastructure result |
| Pre-existing baseline failure | The same failure remained failed before and after the Patch and was not attributed to the candidate |
| Budget exhausted | Tool timeout produced `BUDGET_EXHAUSTED/BUDGET`, never PASS, and cleanup completed |

The stable fingerprint retains tenant, task, workflow, budget and Worker input
while excluding command ID, attempt, deadline, lease and trace metadata. Exact
duplicates and retries therefore return the first committed terminal result;
reusing the key for different Patch, baseline, profile or other business input
is still rejected. Cancellation, budget timeout, heartbeat-expired late results,
base/blob validation, baseline-first verification, candidate isolation,
cleanup, tool-derived facts and deterministic hard-gate ranking remain green.

**Phase 2 re-acceptance: PASS.** The Phase 3 entry Gate is satisfied, but this
task did not start Phase 3 or authorize any automatic Patch publication.
