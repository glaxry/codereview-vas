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
