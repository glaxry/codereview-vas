# D01 v1.0 契约参考

- 状态：Implemented
- 版本：1.0.0
- Owner：Maintainer / D01 contracts owner
- 生成源：`packages/contracts/src/codereview_mas_contracts/`

## 边界

`contracts` 只依赖 Pydantic v2，不导入 persistence、events、应用或模型 SDK。
模型统一使用 strict validation 和 `extra="forbid"`。公共枚举封闭；ID 是 UUIDv4
RootModel；时间必须是 UTC aware datetime；内容哈希是
`sha256:<64 lowercase hex>`。

## 顶层对象

- 通用：`ArtifactRef`、`Evidence`、`ReviewIssue`、`PatchCandidate`、
  `VerificationResult`、`PolicyDecision`、`TestPlan`、`TestTransition`、
  `CheckResult`、`CoverageDelta`、`MemoryRecord`、`ConflictSet`。
- 命令：`StartReviewCommand`、`RequestCancellationCommand`。
- 事件：created、started、waiting-approval、completed、failed、
  cancellation-requested、cancelled 和 worker heartbeat-recorded v1。
- 投影：`ReviewTaskProjection`。

每个顶层对象都有 JSON Schema、minimal-valid、full-valid 和 invalid Golden。
生成的 TypeScript 声明不是源文件，不得手工修改。

## 字段级治理

JSON Schema 是字段名、精确类型、required/default、长度、范围、正则和集合大小
的机器事实源。以下元数据适用于 v1.0 全部字段：

| 对象族 | 产生方 | 消费方 | 默认敏感级别 |
| --- | --- | --- | --- |
| Command | control plane | future worker boundary | internal |
| Event | platform/event producer | projection、scheduler、audit | internal |
| Artifact/Evidence/Issue | analysis boundary | policy、report、verification | confidential |
| Patch/Verification | future patch/verifier boundary | policy、report | confidential |
| Policy/Projection | deterministic core | API、audit、UI projection | internal |
| Memory/Conflict | future verified-memory boundary | future memory curator | confidential |

字段名以 `_seconds`、`_ms`、`_bytes`、`_microusd` 结尾时单位由后缀定义；UTC
datetime 字段必须带时区。ID、枚举和 hash 可以按所在对象的默认级别处理；
`statement`、`claim`、`impact`、artifact URI/内容引用及 error message 至少为
confidential，不得直接进入日志。所有当前字段均 introduced in 1.0.0，尚无
deprecated/removed 字段。字段语义以 Pydantic 模型、枚举和本文件对象边界共同
定义；未来字段必须在同一变更中更新 Schema、Golden 和该治理表。

跨对象一致性分层执行：Pydantic 校验内嵌对象的 tenant；数据库组合外键校验
持久 ID 的 tenant/task/base；Artifact Store 读取时校验 `content_hash`。仅含 ID
的 wire object 不伪装成可在无存储上下文下完成存在性校验。

## Envelope 不变量

Command 包含 command/task/tenant ID、idempotency key、attempt、deadline、lease、
trace、workflow version、budget 和 typed data。Event 包含 CloudEvents
`specversion`、稳定 event type、wire major、schema artifact version、producer、
correlation/causation、per-task sequence、artifact references 和 typed data。

## 变更流程

1. 修改 Pydantic 模型和相应测试。
2. 运行 `python -m uv run python -m tools.generate_contracts`。
3. 审查 JSON Schema、Golden 和 TypeScript 的语义 diff。
4. 运行 `python -m uv run python -m tools.generate_contracts --check` 和
   `npm run types:check`。
5. 公共语义、枚举或状态机变化需 ADR；事件破坏性变化需新 wire major。
