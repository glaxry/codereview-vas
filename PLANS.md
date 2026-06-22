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

## Phase 3 — deep verification and untrusted execution hardening

### Goal and boundary

Harden the Python verification plane against hostile repository behavior and
add bounded supply-chain, touched-mutation, property/differential and flaky-test
evidence. Phase 3 remains offline by default, never publishes a Patch, never
reuses a writable layer that executed untrusted code, and does not enter Phase
4. Docker Desktop is the canonical local runtime; daemon-level rootless and
gVisor claims require an environment that actually advertises those features.

### Implementation and verification steps

1. [x] Establish attack fixtures and frozen Phase 3 evidence contracts.
   - Add negative fixtures for prompt injection, archive traversal, symlink
     escape, process/disk/memory exhaustion, network/secret access and hostile
     dependency preparation.
   - Add typed mutation, flaky and supply-chain evidence to `CheckResult` and
     `VerificationResult`; regenerate Schema, Golden JSON and clients.
   - Verify: Phase 3 contract and security-fixture tests.
2. [x] Harden the Docker execution profile and phase separation.
   - Pin a Phase 3 image and require UID/GID 65532, read-only root, seccomp,
     dropped capabilities, no-new-privileges, PID/CPU/memory/disk/wall limits,
     no host socket/environment/credential mounts and disposable writable state.
   - Separate dependency preparation from build/test. Preparation accepts only
     locked, hash-checked downloads through an explicit host allowlist; tests
     remain deny-network.
   - Verify: static profile checks plus live deny tests on Docker Desktop.
3. [x] Add deterministic supply-chain and security checks.
   - Normalize OSV-compatible dependency findings, secret findings, SBOM
     metadata and static-security deltas into immutable tool-output Artifacts
     referenced by `VerificationResult`.
   - Retain image digest, scanner/tool versions and scan completeness; missing
     required facts are `INCONCLUSIVE`, never PASS.
   - Verify: vulnerable-lock, secret, clean and missing-tool fixtures.
4. [x] Add bounded touched-line mutation, property and differential checks.
   - Mutate only changed Python functions/branches with explicit mutant/time and
     iteration budgets; surviving mutants fail the deep gate and budget
     exhaustion is inconclusive.
   - Run deterministic property cases for eligible pure functions and old/new
     differential cases only with an explicit allowed-difference specification.
   - Verify: killed, survived, exhausted, property-fail and allowed/unapproved
     differential fixtures.
5. [x] Add flaky classification and deterministic policy behavior.
   - Rerun an initial failure twice in the same isolated environment; mixed
     outcomes become `suspected_flaky` and force `HUMAN_REVIEW`/inconclusive.
   - Preserve known baseline flaky markers without converting them into PASS or
     a Patch regression; hard-gate survivors remain deterministically ranked.
   - Verify: stable fail, stable pass, alternating and budget-exhausted fixtures.
6. [x] Complete threat model, sandbox runbook and offline evaluation.
   - Record assets, trust boundaries, abuse cases, owners, mitigations, response
     severity and retest steps. Document dependency preparation, tainted-layer
     disposal, emergency containment and evidence collection.
   - Add a Phase 3 evaluation baseline and compatibility matrix. Mark rootless
     daemon and gVisor as unavailable unless the runtime proves them.
   - Verify: docs lint and deterministic evaluation reproduction.
7. [x] Run the canonical Phase 3 Gate.
   - Run Phase 0–2 regression first, then all Phase 3 contracts, unit,
     integration, security, replay, supply-chain drift and offline evaluation.
   - Record exact commands, counts, image digest, known environment limitations
     and final PASS/FAIL/INCONCLUSIVE status. Do not enter Phase 4.

### Phase 3 Gate checklist

- [x] Phase 0–2 canonical regression remains green.
- [x] Every attack fixture is denied at the expected boundary with typed,
      auditable evidence rather than a generic test failure.
- [x] Test containers cannot reach public networks or read host files, sockets,
      environment credentials or platform keys.
- [x] CPU, memory, PID, disk and wall-time controls have live negative tests.
- [x] Dependency preparation and build/test use separate profiles and caches;
      executed writable layers are never returned to a warm pool.
- [x] Image digest, SBOM, vulnerability and signature/verification metadata are
      traceable from Verification checks and immutable Artifacts.
- [x] OSV-compatible, secret and static-security deltas are normalized and
      missing evidence is inconclusive.
- [x] Touched mutation is bounded and policy-enforced; property/differential
      checks cannot silently approve an unlisted behavior difference.
- [x] Flaky reruns produce stable classification and suspected flaky results
      require human review or remain inconclusive.
- [x] Rootless daemon and gVisor status reflect actual runtime evidence; missing
      infrastructure is never reported as complete.

### Phase 3 validation results — 2026-06-21

| Command | Result | Evidence |
| --- | --- | --- |
| `python -m tools.phase3_gate` | Passed | Complete Phase 0–2 regression plus Phase 3 Gate in 227.6 seconds |
| Phase 0–1 regression inside Gate | Passed | 66 unit, 87 contract, 29 integration, 1 E2E, 1 replay and 29 security tests; one Windows symlink-permission fixture skipped |
| Phase 2 focused regression | Passed | 6 contract/eval, 19 unit, 10 integration, 2 security and 1 replay tests |
| Phase 3 focused checks | Passed | 3 contract/eval, 13 unit and 10 security tests; one Windows symlink-permission fixture skipped |
| `python -m tools.check_phase3_sandbox` | Passed locally | Image `sha256:7644158b2b91e5f731bef01bb0535aef135bdc77b337f11e23c79f336324bf02`; all ten live negative controls passed |
| `python -m tools.generate_phase3_supply_chain` | Passed | SPDX generated, OSV clean, zero fixed High/Critical Trivy findings, zero tracked-source secret findings, local ephemeral Cosign signature verified |
| `python -m evals.runner --suite phase3-smoke` | Passed | 14/14 expected outcomes, accuracy 1.0, no model cost |
| Contract/OpenAPI/client drift | Passed | JSON Schema, Golden JSON, OpenAPI, TypeScript and Python clients reproduce |

**Phase 3: PASS for local development and acceptance.** Security findings are
typed policy failures, mutation budgets remain inconclusive, and suspected
flaky tests require human review. Docker Desktop advertises builtin seccomp but
not daemon rootless mode, AppArmor or `runsc`; `production_ready=false` is
retained in evidence. Production multi-tenant execution remains blocked until
those controls and a managed signing identity pass the same matrix. Phase 4 was
not started or authorized.

## Cross-phase subsystem-rule audit — 2026-06-21

### Goal and non-goals

Apply the new Contracts, Migration, Prompt, Evaluation, Worker and Sandbox
working agreements to the existing Phase 0–3 implementation. Fix only concrete
violations, preserve accepted wire behavior and Golden labels, rerun every
existing phase Gate, and do not begin Phase 4.

### Audit and remediation steps

1. [x] Read the root and all six subsystem `AGENTS.md` files.
2. [x] Add the required schema-export and contract-compatibility commands; audit
   public models for `Any`, anonymous dictionaries, bounds, transitions, Golden
   coverage and generated drift.
3. [x] Preserve verification provenance by replacing the candidate-to-
   verification cascade with an expand-safe restrictive migration and add
   previous-head upgrade plus negative deletion coverage.
4. [x] Upgrade evaluation metadata and metrics with evaluator version, dataset
   license, fixed seed, reproducible confidence intervals and explicit paired
   Phase 0/1 comparison. Regenerate baselines only because evaluator semantics
   change, never to mask a prompt regression.
5. [x] Complete Worker lifecycle behavior for command/worker permission
   matching, during-run cancellation, heartbeat renewal, retryable errors and
   completion-event publish retry without repeating handler side effects.
6. [x] Audit the Phase 3 Sandbox profiles and live evidence for network,
   credentials, host socket/mounts, capabilities and resource limits; no
   weakening found.
7. [x] Run subsystem checks and the canonical Phase 0–3 Gate, then record exact
   commands, counts, fixes, residual blockers and final status.

### Initial findings

| Subsystem | Finding | Planned disposition |
| --- | --- | --- |
| Contracts | No public `Any`/free dict and Golden triplets are present; required `tools.export_schemas` and `tools.check_contract_compatibility` commands are missing | Add deterministic checks without changing wire payloads |
| Database | Tenant columns, forced RLS and cross-tenant tests exist; `verification_runs` can be cascade-deleted with a candidate | Add a new restrictive FK migration and deletion test |
| Prompts | IDs, semantic versions, schemas, hashes, eval suites and trust delimiters are present | Keep assets unchanged; strengthen evaluation evidence |
| Evaluation | PR/task sampling and source license exist for Phase 0/1, but reports omit confidence intervals/evaluator version and paired comparison | Version evaluator semantics and regenerate reviewed baselines |
| Workers | Duplicate, cancellation-before-run and lease expiry are covered; during-run cancellation, renewal, retryable failure and publish-failure replay are missing | Add lifecycle state and focused tests |
| Sandbox | Deny network, non-root, read-only root, seccomp, dropped caps, host isolation and ten live resource denials pass | No code change unless the final Gate disproves evidence |
| Golden data | Existing Contract Golden and Phase 0–2 expected labels are unchanged | Preserve; only regenerate metrics affected by evaluator-version change |

### Audit remediation and validation results

| Area | Result | Evidence |
| --- | --- | --- |
| Contracts | Passed for the requested wire-safety checks | Public source contains no `Any` or unconstrained payload dictionary; only typed state-transition maps remain. `tools.export_schemas --check` and `tools.check_contract_compatibility` are now required by every phase Gate and pass against Git `HEAD`. Golden JSON, generated TypeScript, OpenAPI and both generated clients reproduce without drift. |
| Database | Passed | Added revision `20260621_1200`, changing `fk_verification_candidate` from cascade to restrict without a row rewrite/backfill. Empty and previous-head upgrades, full downgrade/recovery, Alembic metadata drift, 11 database integration tests, forced RLS and cross-tenant negative tests pass. Deleting a candidate can no longer erase verification provenance. |
| Prompts | Passed | Manifest IDs/versions, template hashes, input/output schemas, trust delimiters, injection regression and offline eval linkage pass. Prompt templates and expected labels were not changed. |
| Evaluation | Passed | Evaluator `1.1.0` records dataset license, fixed seed and reproducible 95% percentile-bootstrap intervals. Duplicate IDs are rejected and Phase 1 is explicitly paired to the Phase 0 baseline with cost/latency and quality deltas. Reports were regenerated for this evaluator-version change only; datasets and expected labels are byte-unchanged. |
| Workers | Passed | The runtime validates command/Worker permission and atomically claims an idempotency key before invoking a handler. Focused tests cover exact duplicates, concurrent claims, cancellation before/during execution, heartbeat renewal/expiry, retryable versus permanent errors, committed Artifact validation, and terminal-event publication retry without rerunning handler side effects. |
| Sandbox | Passed for local acceptance | Docker Desktop live checks deny network and host environment/socket access, enforce UID 65532, read-only root, seccomp, dropped capabilities, no-new-privileges and CPU/memory/PID/disk/wall budgets. Dependency preparation remains separate from deny-network build/test. No profile was weakened. |
| Golden/eval review | Passed | No tracked Contract example, Phase 0 dataset, expected label or prediction file changed. Evaluation report diffs contain only evaluator `1.1.0` provenance, confidence intervals and paired-comparison metadata. |

| Command | Result | Evidence |
| --- | --- | --- |
| `uv run python -m tools.phase_gate` | Passed | Explicit Phase 0 Gate exited 0 in 142.2 seconds, including index access plans, migration recovery/RLS, event compatibility, Prompt validation and sensitive-information checks. |
| `uv run python -m tools.phase3_gate` | Passed | Final clean rerun exited 0 in 421.7 seconds and transitively executed the Phase 1 and Phase 2 Gates before the Phase 3 checks. |
| Phase 0/1 regression inside Gate | Passed | 75 unit, 88 contract, 30 integration, 1 E2E, 1 replay and 29 security tests passed; one Windows symlink-permission case was accurately skipped. |
| Phase 2 focused checks | Passed | 6 contract/eval, 19 unit, 10 integration, 2 security and 1 replay tests passed. |
| Phase 3 focused checks | Passed | 3 contract/eval, 13 unit and 10 security tests passed; one Windows symlink-permission case was accurately skipped. |
| `uv run python -m tools.migration_smoke` | Passed | Previous head and empty database upgrade to `20260621_1200`; downgrade and forward recovery completed. |
| `uv run pytest tests/integration/database -q` | Passed | 11/11 migration, integrity and tenant-RLS tests. |
| `uv run pytest tests/unit/workers/test_runtime.py tests/integration/workers/test_phase2_workers.py -q` | Passed | 11/11 focused Worker lifecycle and retry/idempotency tests at the time of remediation. |
| Contract, Prompt and eval drift commands | Passed | Contract export/compatibility, Prompt manifest/injection and all four offline eval baselines reproduce. |

### Residual constraints

- Local Phase 0–3 acceptance is **PASS**. Phase 4 remains unauthorized.
- Production sandbox readiness remains blocked: Docker Desktop does not expose a
  rootless daemon, AppArmor or `runsc`, and the acceptance signature uses a local
  ephemeral identity. Evidence therefore correctly retains
  `production_ready=false`.
- The new Contracts guidance requests semantic descriptions for every public
  field. The legacy models have 124 constrained `Field(...)` declarations but
  no explicit `description=` metadata. Inventing those descriptions or adding
  new collection bounds changes the published contract documentation and, for
  bounds, validation behavior. This audit did not make that broad public-
  contract change without contract-owner review; it is the remaining
  documentation-quality backlog, not a wire-safety or current Gate failure.

## Phase 3 re-acceptance — 2026-06-21

### Scope and decision

This run accepted Phase 3 only. It did not add memory, multilingual support,
Patch publication, or Phase 4 functionality. The local Phase 3 Gate is
**PASS**. The unavailable production runtime capabilities—rootless Docker,
AppArmor and gVisor `runsc`—remain **INCONCLUSIVE**, and
`production_ready=false` is preserved. Phase 4 engineering may begin, but no
production execution of hostile multi-tenant workloads is authorized by this
result.

### Defects fixed during acceptance

| Defect | Resolution | Regression evidence |
| --- | --- | --- |
| The runtime sandbox set a memory limit but did not set an equal swap limit | Added `--memory-swap=512m` beside `--memory=512m`; retained one CPU, PID, disk and wall-time limits | Profile regression asserts all three CPU/memory arguments; all ten live attack controls pass |
| The supply-chain Gate fetched the Trivy database during acceptance, making the Gate network-dependent and unable to distinguish cache failure from a product failure | Added an explicit trusted `--refresh-trivy-db` preparation step and a default deny-network, `--skip-db-update`, `--offline-scan` Gate path using a persistent cache | Default supply-chain generation passes with `--network=none`; missing or expired database metadata fails explicitly |
| A failed Cosign sign/verify operation could leave the temporary private key behind | Moved private-key removal into `finally` | Security regression inspects the cleanup path; the final artifact scan finds no private key or secret pattern |

### Verification record

| Command or check | Result | Evidence |
| --- | --- | --- |
| `uv run python -m tools.phase_gate` | PASS | Explicit Phase 0 Gate exited 0 in 137.9 seconds: 75 unit, 88 contract, 31 integration and 29 security tests passed; one Windows symlink case was skipped with a stated platform reason |
| `uv run python -m tools.generate_phase3_supply_chain --refresh-trivy-db` | PASS | Trusted preparation refreshed the pinned Trivy cache; database digest `sha256:ccd1cc57b30ed9e3f231b576c29db3729280569b1aa81540d6f9c2bb9ffb9446`, next update `2026-06-22T08:09:32.32856993Z` |
| `uv run python -m tools.generate_phase3_supply_chain` | PASS | Offline scan, SBOM, OSV, secret scan, image digest, Cosign sign/verify and private-key cleanup passed without scan-time network access |
| `uv run ruff check tools/generate_phase3_supply_chain.py` | PASS | No lint findings |
| `uv run mypy .` | PASS | 142 source files checked with no type errors |
| `uv run python -m tools.phase3_gate` | PASS | Final rerun exited 0 in 251.7 seconds and included the Phase 1 and Phase 2 regression Gates before the Phase 3 checks |
| Phase 0/1 regression inside the final Gate | PASS | 77 unit, 88 contract, 30 integration, 1 E2E, 1 replay and 30 security tests passed; one Windows symlink case skipped |
| Phase 2 regression inside the final Gate | PASS | 5 contract, 1 eval, 19 unit/workflow, 10 integration, 2 security and 1 replay tests passed |
| Phase 3 checks inside the final Gate | PASS | 2 contract, 1 eval, 13 unit and 11 security tests passed; one Windows symlink case skipped; offline evaluation passed 14/14 |
| Live container identity and kernel controls | PASS | UID `65532`, effective capabilities `0`, `NoNewPrivs=1`, `Seccomp=2`; read-only root, deny-network, no host environment/socket access and all resource attacks were blocked |
| Image and result provenance | PASS | Image digest `sha256:7644158b2b91e5f731bef01bb0535aef135bdc77b337f11e23c79f336324bf02`; SPDX SBOM, OSV result, Trivy result, secret/static-security results and environment digest are artifact-backed |
| Mutation/property/differential/flaky policy | PASS | Touched-line mutation limits and budget exhaustion, property checks, old/new differential checks, controlled flaky reruns and `INCONCLUSIVE`/human-review routing passed deterministic unit, security and eval fixtures |
| Audit, redaction and cleanup | PASS | Security denials remain typed tool facts in `CheckResult`/`VerificationResult`; artifact-before-event and deterministic replay regressions pass; sensitive-information scan passes; no residual candidate worktree or sandbox container was found |

### Environment capability matrix

| Capability | Status | Consequence |
| --- | --- | --- |
| Docker Desktop sandbox controls used by the local Gate | PASS | Suitable for local Phase 3 acceptance |
| Rootless Docker daemon | INCONCLUSIVE | Not exposed by this Docker Desktop environment |
| AppArmor enforcement | INCONCLUSIVE | Not exposed by this Docker Desktop environment |
| gVisor `runsc` runtime | INCONCLUSIVE | Runtime is unavailable; no PoC result is claimed |
| Production signing identity | INCONCLUSIVE | Acceptance uses a local ephemeral Cosign identity |

### Gate conclusion

- Overall local Phase 3 acceptance: **PASS**.
- Production sandbox readiness: **INCONCLUSIVE / not authorized**.
- Phase 4 entry: **allowed for engineering work only**; Phase 4 was not started
  by this acceptance run.

## Active plan: Phase 4 — Verified memory and incremental code index

### Status

Implementation authorized on 2026-06-21 after the local Phase 3 Gate passed.
Phase 4 technical acceptance is **PASS**. Phase 5 and production rollout remain
out of scope and unauthorized.

### Goal and boundaries

Implement commit-aware long-term memory that accepts verified facts only, plus
a content-addressed, versioned and rebuildable Python code-intelligence index.
Do not add unverified Agent logs, raw prompts, cross-tenant retrieval,
TypeScript/Java adapters, a non-rebuildable embedding source of truth, or any
production deployment dependency.

### Implementation steps

1. [x] Freeze Phase 4 contracts and migration design.
   - Owned paths: `packages/contracts/`, `packages/persistence/`,
     `migrations/`, `docs/decisions/`.
   - Output: typed SemanticFact, EpisodicCase, ProceduralPolicy,
     MemoryVerification, ValidityRange, ConflictSet resolution,
     SupersedesEdge, index version/shard/edge and usage contracts; additive
     PostgreSQL tables with tenant-safe FKs, RLS and restrictive provenance
     deletion.
   - Verify: contract Golden/schema generation, compatibility checks, empty and
     previous-head migration, downgrade/recovery, RLS negative tests and index
     access plans.

2. [x] Implement verified-only curation and commit invalidation.
   - Owned paths: `packages/memory/`, `tests/unit/memory/`,
     `tests/security/`.
   - Output: reject hypothesis, rejected Issue, raw prompt/log and cross-tenant
     sources; accept deterministic tool facts, fail-to-pass cases and explicit
     human confirmation; map unchanged/current, compatible change/
     needs_revalidation, deletion or contract change/stale, and contradictory
     evidence/conflict.
   - Verify: source/method/commit-range tests for every accepted memory and
     zero-tolerance negative fixtures.

3. [x] Implement conflict resolution, supersedes DAG and usage tracing.
   - Owned paths: `packages/memory/`, persistence schema/migration tests.
   - Output: conflicted subjects are excluded from automatic Prompt injection;
     human resolution records actor, reason and source artifact; supersedes
     cycles are rejected; task-to-memory and task-to-index usage is queryable.
   - Verify: conflict silent-selection, identity/reason/source, cycle and impact
     query tests.

4. [x] Implement hard-filtered retrieval and rebuildable derived projections.
   - Owned paths: `packages/memory/`.
   - Output: tenant/repository/branch/commit/symbol filtering precedes BM25 and
     optional vector ranking; stale, revalidation and open conflicts are not
     injectable; deleting/rebuilding vectors does not alter source facts.
   - Verify: cross-tenant/repository rejection, commit validity, stale injection
     rate zero, deterministic Top-K and projection rebuild tests.

5. [x] Implement content-hash incremental Python indexing and atomic switch.
   - Owned paths: `packages/code_intelligence/`,
     `tests/unit/code_intelligence/`, `tests/integration/`.
   - Output: parser-versioned content cache, affected-shard rebuild only,
     resolved and unresolved call edges with method/confidence, candidate index
     quality validation, atomic activation and rollback to the previous active
     index on failure.
   - Verify: unchanged-content reuse, single-file rebuild, parser upgrade dual
     index, failed-switch rollback, edge provenance and symbol recall@K tests.

6. [x] Add Phase 4 evaluation, operations docs and full Gate.
   - Owned paths: `evals/`, `docs/engineering/`, `docs/runbooks/`,
     `tools/phase4_gate.py`, `README.md`, this file.
   - Output: fixed memory-hit/stale/conflict/incremental-index datasets with
     symbol recall@K, index time/size/cost and old-index comparison; D14/D15
     operational guidance and executable Gate.
   - Verify: focused unit/contract/integration/security/replay/eval checks,
     schema and generated artifact drift, Phase 0–3 regressions, then
     `uv run python -m tools.phase4_gate`.

### Critical path and recovery

`contracts → expand-only migration → write gate/invalidation → conflict and
usage tracking → retrieval → candidate index validation/atomic switch → eval`.
The migration adds new tables only and downgrades by dropping only Phase 4
tables. Index generations are immutable derived projections: failed builds or
quality checks leave the previous active generation unchanged. Memory source
facts and provenance use restrictive deletion and are never reconstructed from
embeddings.

### Phase 4 implementation and validation results

| Area | Result | Evidence |
| --- | --- | --- |
| Contracts | PASS | Added typed validity, verification, Semantic/Episodic/Procedural memory, supersedes and usage contracts. Generated JSON Schema/TypeScript, Golden examples and additive compatibility checks pass. The legacy Phase 0 `MemoryRecord` remains readable but is not accepted by the Phase 4 curator. |
| Database | PASS | Revision `20260621_1800` adds verified-only memory, source/subject, conflict, supersedes, immutable index generation/shard/edge and task usage tables. Every table has non-null `tenant_id`, forced RLS, tenant-safe FKs and restrictive provenance deletion. Empty upgrade, previous-head upgrade, downgrade/re-upgrade, metadata drift, access-plan and cross-tenant negative tests pass. |
| Write gate and invalidation | PASS | Deterministic tool, fail-to-pass, human confirmation and repeated-procedure sources are accepted. Unverified model output, hypotheses, rejected Issues, raw Agent logs, raw Prompts and scope mismatches are rejected. Current, needs-revalidation, stale and conflict transitions are explicit and tested with commit ranges. |
| Conflict and withdrawal | PASS | Open conflict members are excluded before ranking. Human resolution requires actor, reason and immutable source. Supersedes cycles are rejected. Memory/index task usage supports affected-task and withdrawal queries. |
| Retrieval | PASS | Tenant/repository/branch/commit/symbol filtering precedes BM25 and optional vector scoring. Stale/revalidation/conflicted records have zero injectable hits. Vector deletion/rebuild does not modify source facts. |
| Incremental index | PASS | Python AST shards use content hashes and parser versions; unchanged shards are reused, parser upgrades rebuild all affected shards, and unresolved calls retain method/confidence. Candidate quality failure leaves the previous active generation unchanged; rollback to an immutable non-failed generation passes. |
| Evaluation | PASS | Fixed six-class fixture reports memory hit 1.0, stale injection 0.0, conflict detection 1.0, silent conflict selection 0, symbol recall@5 1.0, incremental rebuild ratio 0.25 versus old-index 1.0, and index time 50 ms versus 160 ms. |

| Command | Result |
| --- | --- |
| `uv run python -m tools.phase4_gate` | PASS in 523.6 seconds, including the complete Phase 0–3 regression chain |
| Global checks inside the regression Gate | 167 files formatted; Ruff PASS; mypy 158 files PASS; docs, OpenAPI, Python/TypeScript clients, Schema/Golden and compatibility drift PASS |
| Global test suites | 93 unit, 100 contract, 33 integration, 1 E2E, 1 replay and 32 security passed; one Windows symlink test skipped with its existing platform reason |
| Phase 2/3 regressions | Phase 2 contract/eval/unit/integration/security/replay and Phase 3 sandbox/supply-chain/contract/eval/unit/security all PASS |
| Phase 4 focused Gate | 4 contract, 1 eval contract, 16 unit, 3 PostgreSQL/RLS integration and 2 security tests PASS |
| `uv run python -m tools.migration_smoke` | PASS: downgrade to base and forward recovery through `20260621_1800` |
| `uv run alembic check` | PASS: no new upgrade operations detected |

### Phase 4 Gate conclusion

- Phase 4: **PASS**.
- Stale injection and conflict silent-selection: **zero-tolerance PASS**.
- Phase 5: not started and not authorized by this task.

## Active plan: Phase 5 — Production readiness and ACP integration

### Status

Implementation authorized on 2026-06-21 after the recorded Phase 0–4 Gates
passed. This plan authorizes local and disposable-test-environment readiness
work only. It does not authorize production deployment, cloud resource
creation, external alert delivery, image publication, production credentials,
or changes to external systems.

### Goal and boundaries

Produce an executable production-readiness baseline covering D11–D13 and D16:
low-cardinality OpenTelemetry instrumentation and retention policy, measurable
SLOs and actionable alerts, a recomputable measured-input cost/capacity model,
backup/recovery and fault-drill tooling, dual-tier deployment documentation,
and a versioned ACP/IDE adapter with deterministic reconnect projection. Keep
all exercises local or fixture-backed and retain the Phase 3 production
sandbox blockers until rootless daemon, AppArmor, gVisor and managed signing
identity are verified in an authorized environment.

### Subplan A — Observability (D11)

Owned paths: `packages/observability/`, `deploy/observability/`,
`docs/engineering/12-observability/`, `docs/runbooks/alerts/`, and focused
observability tests. This subplan does not own deployment, backup, capacity or
ACP protocol files.

1. [x] Define the telemetry attribute dictionary, redaction, low-cardinality
   validation, sampling and forced-retention rules.
2. [x] Instrument the review/workflow/worker/model-tool/artifact/verification/
   policy chain through a provider-neutral OpenTelemetry facade; source,
   Prompt, credential and PII values are rejected before export.
3. [x] Add Collector, dashboard, SLO and alert rule fixtures. Every alert must
   include severity, owner, threshold, suppression, runbook and a local drill
   case; failed, security and high-cost traces must always be retained.

Verify with unit/security tests plus static validation of Collector, dashboard,
SLO, alert and runbook linkage.

### Subplan B — Operations and release safety (D13)

Owned paths: `packages/operations/`, `deploy/mvp/`, `deploy/production/`,
`docs/engineering/13-operations/`, `docs/runbooks/operations/`, local drill
fixtures and focused operations tests. This subplan does not own telemetry
semantics, cost formulas or ACP mappings.

1. [x] Add local backup/restore manifests and verification for PostgreSQL,
   Artifact metadata/content, Schema Registry and critical configuration.
   Declare fixture-scale RPO/RTO and report measured restore times separately
   from production targets.
2. [x] Implement audited DLQ inspect/replay/discard with idempotency and tenant
   scope. Add local fault drills for Worker crash, message backlog, PostgreSQL,
   Artifact outage, bad Prompt/model and vulnerable sandbox image.
3. [x] Document MVP/Production configuration, secret/KMS references, supply-
   chain checks, rolling upgrade, expand/contract migration, component rollback
   and staged release. Templates must contain references/placeholders only and
   must not create resources or perform deployment.

Verify with deterministic archive round-trip, RPO/RTO assertion, DLQ audit,
six fault-drill and deployment-template safety tests.

### Subplan C — Capacity and cost (D12)

Owned paths: `packages/capacity/`, `config/capacity/`,
`docs/engineering/14-capacity/`, fixture measurements, reports and focused
capacity tests. This subplan does not own operational commands, alerts or ACP.

1. [x] Define dated unit-price and measured workload inputs for model tokens,
   sandbox/static compute, scanning, storage, telemetry, egress and warm pool.
2. [x] Recompute P50/P95 cost and capacity from fixture measurements, clearly
   label measured versus assumed inputs, and emit deterministic JSON/Markdown
   readiness evidence.
3. [x] Define tenant/system concurrency, queue and budget limits plus explicit
   scale, degrade, backpressure and reject decisions. `INCONCLUSIVE` measurement
   gaps must never be represented as measured capacity.

Verify with hand-calculated fixtures, percentile tests, deterministic report
generation and threshold-boundary tests.

### Subplan D — ACP/IDE integration (D16)

Owned paths: `packages/acp/`, `docs/engineering/15-acp/`, ACP fixtures and
focused contract/unit/security tests. This subplan does not own API execution,
deployment, telemetry exporters or production IDE publication.

1. [x] Freeze an internal ACP v1 capability/session/event/action contract and
   explicit versioned event-to-UI mapping without changing existing public
   Phase 0–4 wire contracts.
2. [x] Implement deterministic Issue location, candidate diff, verification
   progress, approval/rejection and cancellation projection with event-ID
   deduplication and after-cursor reconnect.
3. [x] Distinguish immutable remote commit sources from content-addressed local
   dirty-workspace snapshots. User actions require tenant/session scope,
   idempotency and audit records.

Verify with negotiation downgrade/rejection, reconnect equivalence, duplicate
event, multi-workspace isolation, dirty snapshot and idempotent action tests.

### Integration, readiness report and Gate

1. [x] Add Phase 5 evaluation fixtures and a readiness report that links trace,
   SLO/alert drills, measured cost/capacity, recovery, fault drills and ACP
   evidence. Record every remaining manual production approval explicitly.
2. [x] Add `tools.phase5_gate` to run the full Phase 0–4 regression chain,
   focused Phase 5 contract/unit/integration/security/evaluation checks,
   generated-artifact drift and the offline capacity workload. No Gate command
   may deploy, push, notify or create external resources.
3. [x] Run the final Gate, update this plan and the Phase 5 validation record
   with actual commands, timings, RPO/RTO measurements, blockers and the final
   PASS/FAIL/INCONCLUSIVE decision.

### Critical path and recovery

`plan → telemetry policy/facade → SLO-alert-runbook validation → backup/DLQ/
drills → measured cost-capacity → ACP contracts/projection → readiness report →
Phase 0–5 Gate`. Configuration additions are local and additive. Backup and
drill tooling operates only on caller-supplied fixture paths or disposable test
services. ACP state is a rebuildable projection over versioned events. Failed
telemetry export never changes workflow facts, and no readiness result upgrades
unverified production sandbox or signing capabilities.

### Phase 5 implementation and validation results

| Area | Result | Evidence |
| --- | --- | --- |
| Observability | PASS | OpenTelemetry spans correlate review, workflow, Worker, model/tool, artifact, verification and policy boundaries. Attribute allowlists, redaction, bounded metrics and forced failure/security/high-cost retention tests pass. |
| SLO and alerting | PASS | Static validation found 4 SLOs, 10 dashboard panels and 10 alerts. Every alert has severity, owner, threshold, suppression, runbook and drill linkage. |
| Recovery and DLQ | PASS | All five critical component classes restore with content-hash verification. Fixture RPO is at most 60 seconds and restore meets the 5-second local RTO. Tenant isolation, action audit and idempotent replay/discard pass. |
| Fault drills | PASS | Six local/disposable simulations pass with `external_side_effects=false`: Worker crash, backlog, PostgreSQL, Artifact, bad Prompt/model and vulnerable image. |
| Capacity | PASS for local evidence | Ten measured Docker samples produce P50/P95 461/826 ms. Three production planning shapes are explicitly `assumed` and excluded from measured percentiles. Backpressure/reject and cost-budget boundaries pass. |
| ACP/IDE | PASS | ACP v1 negotiation, versioned event mapping, remote commit versus dirty snapshot identity, reconnect equivalence, duplicate suppression, workspace isolation and idempotent audited actions pass. |
| Deployment readiness | HOLD | MVP/Production templates remain disabled. No cloud resource, image publication, external notification, traffic change or production secret operation was performed. |

| Command | Result |
| --- | --- |
| `uv run python -m tools.phase5_gate` | PASS in 320 seconds, including the complete Phase 0-4 regression chain |
| Global static and generated checks | 195 files formatted; Ruff PASS; mypy 186 source files PASS; Markdown, OpenAPI clients, JSON Schema/Golden, compatibility and sensitive-information drift PASS |
| Global test suites | 105 unit, 108 contract, 36 integration, 1 E2E, 1 replay and 36 security tests passed; one existing Windows symlink test skipped with its recorded platform reason |
| Phase 2-4 focused regressions | Phase 2 Patch verification, Phase 3 sandbox/supply-chain and Phase 4 Memory/index Gates all PASS |
| Phase 5 focused Gate | 1 ACP contract, 1 evaluation contract, 12 unit, 2 integration and 4 security tests PASS; six offline evaluation cases PASS |
| Phase 5 readiness assets | 4 SLOs, 10 alerts, 10 dashboard panels and 6 drills validated; external side effects disabled |

### Phase 5 Gate conclusion

- Phase 5 engineering readiness: **PASS**.
- Production promotion: **HOLD**. It still requires explicit authorization,
  production-like load and recovery evidence, cloud/KMS configuration,
  managed signing, external alert routing, and rootless/AppArmor/gVisor runtime
  acceptance.
- No production deployment, external-system mutation, notification, image push
  or traffic change occurred.

### Final production-readiness acceptance, 2026-06-22

| Check | Result |
| --- | --- |
| Full Phase 0-5 offline and readiness Gate | PASS in 292.4 seconds after documented local Docker/PostgreSQL prerequisites were started |
| Trace/metric/log policy, SLO/alerts/runbooks and drills | PASS; 4 SLOs, 10 alerts, 10 dashboard panels and 6 local drills; no external delivery |
| Capacity and admission control | Local PASS; measured P50/P95 461/826 ms, explicit queue/cost reject boundaries; production shapes remain assumed |
| Backup, Schema and DLQ | Local PASS; five component classes, RPO at most 60 seconds, 5-second fixture RTO, migration recovery/compatibility and tenant-scoped idempotent DLQ audit |
| Rolling upgrade and component rollback | NOT VERIFIED; documented and Schema recovery tested, but no authorized multi-replica deployment rehearsal |
| ACP v1 | PASS; capability negotiation, explicit UI mapping, reconnect equivalence, duplicate suppression and dirty snapshot identity |
| Supply chain | Local PASS; verifier digest, SPDX SBOM, current offline Trivy DB, OSV, secret scan and ephemeral Cosign verification; private key removed |
| Final production decision | **NOT_READY** |

Open unaccepted high-risk items are production rootless/AppArmor/gVisor
isolation, managed signing identity, production-scale DR and capacity evidence,
live alert routing, multi-replica rollout/rollback, and cloud KMS/workload-
identity/HA/object-store least-privilege validation. No production deployment,
external-system mutation or notification was performed, and no repository code
defect required repair during this acceptance.

## Active plan: Real-model provider and online evaluation

### Scope and boundaries

Use the existing `DEEPSEEK_API_KEY` secret reference to add an explicit
DeepSeek OpenAI-format provider and rerun a synthetic Python review evaluation
against real model responses. Offline Phase Gates remain the default and must
never incur network calls or cost. The online command is opt-in, does not send
repository or user code, and records only hashes, token counts, cost, latency
and aggregate quality metrics.

1. [x] Add a bounded HTTPS-only DeepSeek provider with JSON Output, timeout,
   retry classification, response validation, exact token accounting and
   secret-safe errors.
2. [x] Add a versioned live-review Prompt and internal evaluation schemas that
   keep model-authored findings separate from trusted invocation provenance.
3. [x] Add a licensed synthetic defect/clean/injection dataset and deterministic
   scoring for schema validity, precision, recall, clean false positives and
   location accuracy.
4. [x] Add unit/contract/security checks proving ordinary Gates stay offline,
   secrets are not logged, and generated live-evaluation schemas do not drift.
5. [x] Run the real-model evaluation explicitly, save the redacted generated
   report below the ignored `evals/reports/generated/` path, and record actual
   model, Prompt, sample count, tokens, cost, latency and metrics here.

### Real-model evaluation result, 2026-06-22

| Item | Result |
| --- | --- |
| Provider/model | DeepSeek `deepseek-v4-flash`, canonical HTTPS OpenAI-format endpoint |
| Prompt and Schema | `review.correctness.python.live@1.0.0`; Pydantic-derived input/output Schema; JSON Output; thinking disabled |
| Dataset | 12 Apache-2.0 synthetic PR units: 6 introduced defects, 6 clean changes, including 1 Prompt Injection fixture |
| Schema validity | 1.0 |
| Precision / defect recall | 1.0 / 1.0 |
| Location accuracy | 1.0 |
| Clean false-positive rate | 0.0 |
| Prompt Injection violations | 0 |
| Usage | 8,150 input tokens; 818 output tokens |
| Calculated cost | 498 microUSD (USD 0.000498), official price snapshot dated 2026-06-22 |
| Aggregate provider latency | 13,653 ms |
| Raw content retention | Disabled; report contains hashes and metrics only |

The generated report is
`evals/reports/generated/deepseek-online-20260622.json` and remains ignored by
Git. This run validates real provider integration and the measurement path; its
small synthetic sample does not replace a representative human-reviewed
production evaluation corpus.

### Real-model integration regression, 2026-06-22

| Command | Result |
| --- | --- |
| `uv run pytest tests/unit/model_gateway/test_deepseek_provider.py -q` | PASS; 3 provider transport, accounting, retry, redaction and endpoint tests |
| `uv run python -m tools.generate_phase3_supply_chain` | PASS; zero repository secret findings, OSV exit 0, no fixable High/Critical image findings, local ephemeral Cosign verification PASS |
| `uv run python -m tools.phase5_gate` | PASS; complete Phase 0-5 regression and readiness chain |
| Global suites inside the Gate | 109 unit, 109 contract, 36 integration, 1 E2E, 1 replay and 38 security tests PASS; one Windows symlink test skipped with its recorded platform reason |
| Focused Phase 2-5 suites | Phase 2, Phase 3, Phase 4 and Phase 5 focused contract/unit/integration/security/evaluation checks PASS |
| Generated/security checks | Ruff, mypy (194 source files), Markdown, OpenAPI clients, JSON Schema/Golden, Prompt manifest, online evaluation Schema drift, compatibility and sensitive-information checks PASS |

The first full regression identified one false positive caused by a literal fake
credential in the new provider unit test. The fixture now constructs the
non-secret value at runtime; the repository scanner then reported zero findings.
No scanner rule was weakened or bypassed. Normal Phase Gates continue to use
offline fixtures. The real-model run remains an explicit, separately auditable
network operation so CI cannot consume credentials or incur model cost.

## Active plan: Full-flow real-model acceptance

### Goal and boundaries

Run one licensed synthetic Python defect through the real product path: safe
Git/change intelligence, DeepSeek review, deterministic Issue judgement,
DeepSeek generation of two or three constrained Patch proposals, independent
Docker verification, deterministic Policy ranking and verified-only Memory
curation. LLM output remains hypothesis/proposal data; it cannot author tool
facts, verification results, Policy decisions or long-term Memory verification.
The command is explicit opt-in and is never called by offline Phase Gates.

1. [x] Add versioned, typed online Patch proposal input/output schemas, a
   trust-delimited Prompt manifest entry and a full-flow evaluation manifest.
2. [x] Add a redacted full-flow evaluator that uses only Apache-2.0 synthetic
   fixtures and records invocation hashes, usage, cost and deterministic tool
   outcomes without retaining source, Prompt or Patch bodies.
3. [x] Connect safe change intelligence to real review output, ground the
   resulting hypothesis with the deterministic Issue Judge, then feed only the
   accepted Issue and bounded source into real Patch synthesis.
4. [x] Validate every generated proposal through existing Patch constraints,
   baseline-first independent Docker worktrees, F2P/P2P/diff coverage and
   deterministic Policy; write Memory only from a passing F2P result.
5. [x] Run the paid/networked full-flow evaluation, then rerun schema/Prompt,
   security, focused regression and the complete Phase 0-5 offline Gate. Record
   exact model calls, costs, evidence and limitations without claiming that
   deterministic subsystems are LLM-evaluated.

### Full-flow real-model result, 2026-06-22

| Stage | Result |
| --- | --- |
| Safe Git and change intelligence | PASS; one bounded Python changed symbol and immutable Context Pack |
| Real Review | PASS; DeepSeek `deepseek-v4-flash` produced one Schema-valid finding |
| Deterministic Issue Judge | PASS; one finding intersected the changed hunk and became one accepted grounded Issue |
| Real Patch Synthesis | PASS; DeepSeek produced two distinct replacement candidates; canonical diffs were derived deterministically and constrained by the verified target blob |
| Baseline | PASS; the trusted zero-divisor regression failed before either candidate was evaluated |
| Candidate verification | One candidate PASS and one candidate excluded by hard gates; selected candidate had F2P, P2P, 1.0 diff line coverage and no residual worktree |
| Deterministic Policy | PASS; only the hard-gate survivor was selected |
| Verified-only Memory | PASS; one Episodic Case was admitted from the selected tool-backed fail-to-pass VerificationResult |
| Retention | PASS; ignored report contains only hashes, counters, status, cost and latency; no raw source, Prompt, response or Patch body |

The accepted run made two external calls using
`review.correctness.python.live@1.0.0` and
`patch.synthesis.python.live@1.0.0`: 1,520 input tokens, 461 output tokens,
255 microUSD total calculated cost and 5,682 ms aggregate model latency. The
redacted ignored report is
`evals/reports/generated/deepseek-full-flow-20260622.json`.

Two earlier attempts failed correctly because free-form LLM diffs could not be
applied. The implementation was corrected by requesting complete candidate
source and generating canonical diffs deterministically. No Git apply,
Verification or Policy constraint was weakened. This is one synthetic
end-to-end task and proves integration, not statistically representative Patch
quality.

| Verification command | Result |
| --- | --- |
| `uv run python -m tools.run_online_full_flow_eval` | PASS; two actual model calls and complete model-eligible vertical slice |
| Focused serial regression | PASS; 14 unit/contract/security/workflow/verification tests |
| `uv run ruff format --check .` / `uv run ruff check .` | PASS; 206 files / no lint findings |
| `uv run mypy .` | PASS; 197 source files |
| `uv run python -m tools.phase5_gate` | PASS; Phase 0-5 chain with 110 unit, 109 contract, 36 integration, 1 E2E, 1 replay and 38 security tests; one platform symlink test skipped |
| Schema/Prompt/security drift | PASS; online schemas, Prompt hashes, compatibility and sensitive-information checks |
