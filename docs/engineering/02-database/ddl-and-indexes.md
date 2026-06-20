# D02 v1.0 DDL 与索引

- 状态：Implemented
- Owner：Maintainer / D02 persistence owner
- Migration：`20260620_0001`
- 可执行源：`migrations/versions/20260620_0001_phase0_foundation.py`

PostgreSQL 版本为 16，使用 `public` namespace，Phase 0 不要求额外 extension。

## 表

Phase 0 持久化 tenants、repositories、repository snapshots、review tasks、artifact
metadata、task events、event outbox、issues、evidence links、patch candidates、
verification runs 和 policy decisions。Artifact body、仓库内容、完整日志和向量不
进入 PostgreSQL。

所有跨租户引用都同时携带 `tenant_id`。任务事件以
`(tenant_id, task_id, sequence)` 唯一；issue fingerprint 在任务内唯一；artifact
content hash 在租户内唯一。数据库约束校验 hash、Git SHA、confidence、size、
sequence 和 task status 的基本范围。

Evidence→Issue、Patch→Issue、Verification→Candidate 以及
PolicyDecision→Verification 使用 tenant/task 组合外键。Verification 还绑定
candidate `base_sha`，并对 baseline/result artifact 使用 tenant-safe 外键。所有
封闭枚举在数据库使用 `VARCHAR + CHECK`，避免无约束状态字符串。

## 索引与访问模式

| 索引 | 支持的查询 |
| --- | --- |
| `ix_task_events_task_sequence` | 按任务顺序回放 |
| `ix_task_events_created_at` | 事件审计时间窗口 |
| `ix_event_outbox_unpublished` | publisher 扫描未发布事件 |
| `ix_issues_history` | 租户/仓库/fingerprint 历史查询 |
| `ix_verification_runs_candidate_started` | candidate 最近验证记录 |

生产数据量出现后，必须基于实际 `EXPLAIN (ANALYZE, BUFFERS)` 证据调整索引；
Phase 0 不预建推测性的搜索或向量索引。

`python -m uv run python -m tools.explain_phase0_queries` 对四个目标查询执行
`EXPLAIN` 并断言上述索引可用。小型 fixture 会关闭 seqscan；这证明索引结构与
查询匹配，不替代生产规模的 planner/耗时测试。

## 分区、保留与容量

Phase 0 不分区。达到任一条件时重新评估 `task_events` 月分区：单表超过 1000 万
行、索引超过可用内存的 25%，或 retention delete 持续超过维护窗口。Artifact
body 不进入数据库。正式删除/归档期限尚未获批，因此当前不执行自动 retention。

可重算容量公式：

```text
monthly_db_bytes = T * (E * J + A * M + relational_bytes_per_task)
retained_db_bytes = monthly_db_bytes * R
```

示例参数 `T=10000`、`E=50`、`J=2048`、`A=20`、`M=512`、relational
bytes/task=`4096`、`R=12`，得到每月 `1,167,360,000` bytes，12 个月
`14,008,320,000` bytes。重算命令：

```powershell
python -m uv run python -m tools.capacity_model `
  --tasks-per-month 10000 --events-per-task 50 --event-json-bytes 2048 `
  --artifacts-per-task 20 --artifact-metadata-bytes 512 `
  --relational-bytes-per-task 4096 --retention-months 12
```

生产准入前仍需用真实事件大小、租户任务量和 PostgreSQL overhead 替换示例输入，
并记录 `EXPLAIN (ANALYZE, BUFFERS)` 与 migration wall time。
