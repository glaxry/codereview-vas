# CodeReview-MAS

## Phase 5 production-readiness baseline

Phase 5 adds privacy-safe OpenTelemetry correlation, SLO/dashboard/alert
fixtures with linked runbooks, reproducible local backup and DLQ workflows,
measured-input cost/capacity evidence, six local fault drills, disabled
MVP/Production deployment templates, and a versioned ACP v1 projection with
idempotent reconnect. It does not deploy, publish images, create cloud
resources, deliver external alerts, or authorize production promotion.

Run all historical Gates and the Phase 5 engineering-readiness Gate:

```powershell
uv run python -m tools.phase5_gate
```

The resulting PASS is an engineering-readiness result only. Production
promotion remains blocked on the explicitly listed human and environment
approvals in the Phase 5 readiness report.

Real-model evaluation is separate and opt-in. With `DEEPSEEK_API_KEY` present
in the environment or ignored local `.env`, run:

```powershell
uv run python -m tools.run_online_model_eval
uv run python -m tools.run_online_full_flow_eval
```

These paid commands send only checked-in synthetic evaluation fixtures. The
first measures review quality across 12 PR units. The second runs a complete
model-eligible vertical slice: real review, deterministic Issue judgement,
real Patch synthesis, Docker verification, Policy ranking and verified-only
Memory curation. Neither command is invoked by the offline Phase Gates.

## Phase 4 verified memory and incremental index

Phase 4 adds verified-only Semantic/Episodic/Procedural memory, commit-aware
invalidation and human conflict resolution, tenant/repository/commit/symbol
hard-filtered BM25/vector retrieval, usage tracing, and content-addressed
Python index generations with parser-version invalidation and atomic switch.
Embeddings remain a rebuildable projection; raw Prompts, Agent logs and model
hypotheses are not long-term memory.

Run the Phase 0-3 regression and complete Phase 4 Gate:

```powershell
python -m uv run python -m tools.phase4_gate
```

## Phase 3 security and deep verification

Phase 3 hardens Python candidate verification with a deny-network/non-root/read-only Docker
boundary, separated dependency preparation, SPDX/Trivy/OSV/secret evidence, touched-line mutation,
bounded property/differential checks, and controlled flaky classification. It does not publish a
Patch or enter Phase 4.

Run the full Phase 0-2 regression and Phase 3 Gate:

```powershell
python -m uv run python -m tools.phase3_gate
```

Local Docker Desktop acceptance is not production authorization. Production still requires a
rootless daemon, AppArmor or an approved equivalent, gVisor `runsc`, and managed CI signing.

## Phase 2 verification

Phase 2 adds Python-only minimal Patch proposals, immutable baseline evidence,
one detached worktree and bounded sandbox per candidate, fail-to-pass and
pass-to-pass transitions, changed-line/branch coverage, and deterministic hard
gates plus ranking. It does not commit, push, open a PR, merge, or enter Phase 3.

Run the complete prerequisite and Phase 2 Gate:

```powershell
python -m uv run python -m tools.phase2_gate
```

面向 Pull Request 的证据驱动、多智能体代码审查与自动修复系统。

当前仓库完成 Phase 1 Python PR 增量审查最小切片：安全 Git diff、Python
AST/Tree-sitter 变更符号、预算化 Context Pack、fake-provider Review
hypothesis、确定性 Issue Judge、不可变 JSON/Markdown report、FastAPI/OpenAPI
与可续传 SSE。严格 Phase 1 层另包含六类 Worker 契约、拒绝执行的
Patch/Verification stub、鉴权/限流、签名 Webhook、Python/TypeScript 客户端和
digest-pinned 非 root 容器基线。自动 Patch、仓库代码执行、前端和生产部署不在
本阶段。

## 环境要求

- Python 3.14.4（必须精确匹配 `.python-version`）
- uv 0.11.23 或兼容版本
- Node.js 24 与 npm
- Docker Desktop 29.4.1（本地唯一支持的容器运行时，不需要 WSL）

## 本地启动

```powershell
python --version
python -m uv sync --all-extras --dev --locked
npm ci
docker compose -f deploy/docker/compose.phase0.yml up -d --wait postgres
```

默认本地数据库地址由 `alembic.ini` 提供。若使用外部测试库，设置
`DATABASE_URL`；该账号必须能够在一次性测试库中创建角色、表、RLS 策略和
触发器。不得将 Phase 0 测试指向共享或生产数据库。

## 验证

完整 Gate：

```powershell
python -m uv run python -m tools.phase_gate
python -m uv run python -m tools.phase1_gate
```

本地 D05 验收使用 Docker Desktop：

```powershell
python -m uv run python -m tools.check_sandbox_baseline --runtime
python -m uv run python -m tools.check_phase2_sandbox
python -m tools.generate_sandbox_attestations
```

第二条命令生成 SPDX SBOM、Trivy 扫描、镜像 digest 和已验签的 Cosign
bundle 到 `.artifacts/sandbox/phase1/`。本地临时私钥不会被保留或提交。

常用分项检查：

```powershell
python -m uv run ruff format --check .
python -m uv run ruff check .
python -m uv run mypy .
python -m uv run pytest tests/unit -q
python -m uv run pytest tests/contract -q
python -m uv run pytest tests/integration -q
python -m uv run pytest tests/security -q
python -m uv run python -m evals.runner --suite smoke
python -m uv run python -m evals.runner --suite phase1-smoke
```

## 包边界

- `packages/contracts`：公共类型、消息契约、状态机和生成源。
- `packages/persistence`：SQLAlchemy 元数据和 PostgreSQL 连接边界。
- `packages/events`：兼容性、事件存储和投影回放。
- `packages/model_gateway`：Phase 0 仅包含 Prompt manifest 校验。
- `packages/memory`：verified-only Memory、失效、冲突、检索与影响追踪。
- `packages/artifacts`：本地不可变内容寻址 Artifact Store。
- `packages/code_intelligence`：安全 Git 接入和 Python 增量分析。
- `packages/workflow`：幂等 Review/Judge/Report 垂直切片。
- `apps/api`：不执行仓库代码的 FastAPI 控制面和 OpenAPI。
- `apps/worker`：独立 Worker lifecycle、幂等和 Artifact-before-event 边界。
- `evals`：确定性离线评测，不导入 Worker 或模型 SDK。

依赖方向是 `contracts <- persistence <- events`，以及
`contracts <- model_gateway/code_intelligence/artifacts <- workflow`。API 只依赖
contracts；迁移可以读取 persistence 元数据，核心包不得依赖 `apps/`。

## 文档

- [架构设计 v2](docs/specs/architecture-v2.md)
- [工程交付计划 v2.1](docs/specs/engineering-delivery-v2.1.md)
- [Phase 0 实施计划](PLANS.md)
- [Phase 0 架构决策](docs/decisions/0001-phase0-foundation.md)
- [Phase 0 验证记录](docs/engineering/00-roadmap/phase0-validation-record.md)
- [Phase 1 Worker 契约](docs/engineering/04-workers/overview.md)
- [Phase 1 API/OpenAPI](docs/engineering/07-api/openapi.md)
- [Phase 4 verified Memory](docs/engineering/10-memory/verified-memory.md)
- [Phase 4 incremental index](docs/engineering/11-code-index/incremental-index.md)
- [Phase 4 validation record](docs/engineering/00-roadmap/phase4-validation-record.md)
- [Phase 5 readiness report](docs/engineering/13-operations/phase5-readiness-report.md)
- [Phase 5 validation record](docs/engineering/00-roadmap/phase5-validation-record.md)
- [智能体协作约定](AGENTS.md)

工程契约文档位于 `docs/engineering/`，架构决策位于 `docs/decisions/`，运行
手册位于 `docs/runbooks/`。
