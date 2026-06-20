# D02 v1.0 Migration 策略

- 状态：Implemented
- Owner：Maintainer / D02 persistence owner
- 工具：Alembic + PostgreSQL 16

## 初始顺序

1. tenants、repositories、repository snapshots。
2. review tasks 和 artifact metadata。
3. append-only task events、outbox 和 projection fields。
4. issues、evidence、patch candidates、verification 和 policy decisions。
5. constraints、indexes、grants、trigger 和 forced RLS。

## 规则

- 新增可空字段或新表先 expand；部署兼容读写后回填；最后 contract。
- 破坏性 DDL、长锁操作和数据回填不得混在一个生产步骤。
- 每个 migration 都要说明恢复路径，并在空 PostgreSQL 16 数据库验证 upgrade。
- 初始 migration 支持测试库 downgrade/re-upgrade。未来生产恢复优先 roll-forward，
  不将 destructive downgrade 当成常规策略。
- `task_events` 有拒绝 UPDATE/DELETE 的触发器。修正只能追加新事实，不能改历史。

## 验证

```powershell
python -m uv run python -m tools.migration_smoke
python -m uv run pytest tests/integration/database -q
```

上述命令只能面向 disposable database。
