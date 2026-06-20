# ADR-0001: Phase 0 工程地基

- 状态：Accepted
- 日期：2026-06-20
- 决策者：Maintainer
- 适用范围：D01、D02、D03、D06 与 D08 Phase 0 骨架

## 背景

Phase 0 需要先冻结可执行的公共契约、租户数据库边界、事件演进规则和离线
回归入口，同时不引入业务 Worker、模型调用或生产部署。维护者已明确选择
本机 Python 3.14.4，并批准推荐的依赖和安全边界。

## 决策

1. 使用 Python 3.14.4 与 uv workspace。边界包独立声明依赖，根项目锁定完整
   开发环境。
2. Pydantic v2 是公共对象和 Draft 2020-12 JSON Schema 的唯一生成源。
3. 线上的强类型 ID 使用 UUIDv4；数据库使用 PostgreSQL 原生 UUID。
4. `packages/persistence` 独占 SQLAlchemy 2 和 Psycopg 3；`contracts` 不依赖
   数据库实现。
5. PostgreSQL 16 是数据库行为的验证目标。租户表使用非空 `tenant_id`、
   tenant-safe 外键、强制 RLS 和非 owner 的 `codereview_app` 角色。
6. 请求事务内使用 `SET LOCAL app.tenant_id`，避免连接池复用时残留租户上下文。
7. 任务事件按任务分配单调递增 `sequence`。事件、任务投影和 outbox 在同一
   数据库事务中写入；交付语义为 at-least-once。
8. 生产者严格拒绝未知字段。版本感知的消费者可忽略新增未知字段；删除字段、
   改变类型或新增必填字段视为破坏性变更。
9. Prompt 使用 manifest、SemVer、模板 SHA-256 和 schema 引用管理。
10. Phase 0 评测仅使用确定性 fixture，模型名为 `no-model-fixture`，费用和延迟
    记录为零，不产生产品质量结论。
11. GitHub Actions 执行与本地相同的 `tools.phase_gate`。
12. D01 在 Phase 0 定义 `MemoryRecord` 和 `ConflictSet` 的最小元数据契约，但不
    实现记忆存储、检索或失效 Worker。
13. `ReviewTaskProjection.final_decision` 使用封闭的 `PolicyDecisionKind`；Patch
    使用封闭的 `PatchCandidateStatus`。
14. 数据库枚举使用 `VARCHAR + CHECK`，不使用 PostgreSQL ENUM。跨对象引用使用
    tenant/task 组合外键；PolicyDecision 与 Verification 使用关联表。
15. Verification 持久化 `base_sha`，并通过组合外键与 candidate 的 task/base
    保持一致；baseline/result artifact 使用 tenant-safe 外键。
16. Phase 0 用参数化容量模型和 fixture EXPLAIN 证明结构可计算、索引可用；真实
    生产规模 migration timing 和 planner evidence 在获得真实负载参数后、生产
    准入前执行，不作为 Phase 1 功能开发的前置条件。

## 生产依赖

- Pydantic 2.x
- SQLAlchemy 2.x
- Psycopg 3.x（binary extra）
- Alembic 1.x
- PyYAML 6.x

未引入 FastAPI，因为 Phase 0 没有 API 交付物；未引入 Redis、Kafka、Temporal、
LangGraph、向量库或模型 SDK。

## 后果

- Python 3.14.4 是精确运行时约束；CI 镜像必须可提供该版本。
- RLS 和索引只能由 PostgreSQL 16 集成测试证明，SQLite 不能替代。
- UUIDv4 不提供时间有序性；需要按任务顺序时必须使用事件 `sequence`。
- 初始 migration 的 downgrade 仅用于一次性开发/测试数据库。后续破坏性变更
  必须使用 expand/contract，而不是依赖生产 downgrade。
- 新事件 major、状态转换、生产依赖或 RLS 边界变化需要新的 ADR。
- 当前初始 migration 尚未发布，可以原地修订；建立首次基线提交后 migration
  视为不可变，只能通过新 migration 演进。
