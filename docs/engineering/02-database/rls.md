# D02 v1.0 Tenant RLS

- 状态：Implemented
- Owner：Maintainer / D02 persistence and security owner
- 应用角色：`codereview_app`（NOLOGIN、NOBYPASSRLS）

所有 Phase 0 表都启用并强制 RLS。`tenants` 以 `id` 匹配上下文；其他表以非空
`tenant_id` 匹配：

```sql
SET LOCAL app.tenant_id = '<tenant-uuid>';
SET LOCAL ROLE codereview_app;
```

上下文必须在事务内设置。未设置、空值、格式错误或跨租户 ID 都不能获得数据。
应用不得以 migration owner 或 BYPASSRLS 角色运行。

`tests/integration/database/test_rls.py` 使用非 owner 角色验证同租户读写、跨租户
不可见以及跨租户写入失败。不得用 SQLite 或 PostgreSQL owner 会话代替该验证。
