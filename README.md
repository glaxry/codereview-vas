# CodeReview-MAS

面向 Pull Request 的证据驱动、多智能体代码审查与自动修复系统。

当前仓库完成 Phase 0 工程地基：版本化契约、PostgreSQL/Alembic、事件兼容与
确定性回放、Prompt manifest，以及不调用付费模型的离线评测 smoke。业务
Worker、自动 Patch、前端、完整沙箱和生产部署不在本阶段。

## 环境要求

- Python 3.14.4（必须精确匹配 `.python-version`）
- uv 0.11.23 或兼容版本
- Node.js 24 与 npm
- Docker Desktop，或可用的 PostgreSQL 16 实例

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
```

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
```

## 包边界

- `packages/contracts`：公共类型、消息契约、状态机和生成源。
- `packages/persistence`：SQLAlchemy 元数据和 PostgreSQL 连接边界。
- `packages/events`：兼容性、事件存储和投影回放。
- `packages/model_gateway`：Phase 0 仅包含 Prompt manifest 校验。
- `evals`：确定性离线评测，不导入 Worker 或模型 SDK。

依赖方向是 `contracts <- persistence <- events`，以及
`contracts <- model_gateway`。迁移可以读取 persistence 元数据；核心包不得
依赖未来的 `apps/`。

## 文档

- [架构设计 v2](docs/specs/architecture-v2.md)
- [工程交付计划 v2.1](docs/specs/engineering-delivery-v2.1.md)
- [Phase 0 实施计划](PLANS.md)
- [Phase 0 架构决策](docs/decisions/0001-phase0-foundation.md)
- [Phase 0 验证记录](docs/engineering/00-roadmap/phase0-validation-record.md)
- [智能体协作约定](AGENTS.md)

工程契约文档位于 `docs/engineering/`，架构决策位于 `docs/decisions/`，运行
手册位于 `docs/runbooks/`。
