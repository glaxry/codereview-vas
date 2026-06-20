# D03 v1.0 事件演进与回放

- 状态：Implemented
- Owner：Maintainer / D03 events owner
- Registry：`packages/contracts/schemas/events/registry.json`

事件 type 包含 wire major（例如 `codereview.task.created.v1`），同时独立记录
schema artifact version、workflow version 和 producer name/version。不能用模型名
或部署版本替代这些维度。

## 兼容性

- 同一 wire major 可新增 optional field。
- 删除 property、改变 type、删除 enum value或把 optional 变成 required 都是
  breaking change。
- breaking change 必须发布新的 major event type，并保留 N-1 消费路径。
- producer 使用严格 Pydantic 模型；版本感知 consumer 对顶层和 data 的新增未知
  字段进行容忍解码。

Registry 对每个事件显式记录 producer/consumer owner 和版本、introduced、
deprecated、sunset、status、example 与 migration notes。初始 active 事件的
deprecated/sunset 为 null，不能省略。`compatibility/` 保存一组 1.0.0→1.1.0
additive N-1/N fixture；CI 必须实际读取两份 Schema 并验证新增 optional 字段兼容。
fixture 只验证演进机制，不冒充已发布的 1.1.0 生产事件。

## 交付与回放

`append_event` 在同一事务中锁定 task，检查连续 sequence，追加 immutable event、
写入 outbox 并更新 projection version。相同 event ID 和内容重复提交返回 no-op；
相同 ID 不同内容会失败。

纯函数 replay 要求首个事件为 sequence 1 的 created，后续必须连续且属于同一
tenant/task。重复事件不改变结果；终态后的非法状态事件和 sequence gap 失败。
artifact references 按 ID 合并和排序，因此同一序列输出 byte-identical JSON。

## 验证

```powershell
python -m uv run python -m tools.check_event_compatibility
python -m uv run pytest tests/unit/events tests/contract/events -q
python -m uv run pytest tests/integration/events -q
```
