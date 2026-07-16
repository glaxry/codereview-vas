# STAR 项目故事

这些故事基于仓库事实写成“可用骨架”。个人角色、时间压力、协作对象和主观判断无法从代码证明，均需本人补充。

## 1. 架构设计：从自由 Agent 到能力型 Worker

- **S：**设计目标包含 Review、Patch、执行和 Memory，若用共享 blackboard 会难以审计。
- **T：**建立清晰职责、权限和失败边界。
- **A：**按 Change/Review/Judge/Report/Patch/Verify 拆能力，用 typed Command/Event 和 ArtifactRef 协作。
- **R：**形成 ADR、Contracts 和 Worker tests；本地流程可重放。不能说已部署分布式集群。
- 【需要本人补充】你在此决策中的角色、是否比较过原型及评审反馈。

## 2. 技术选型：PostgreSQL 而非多套基础设施

- **S：**系统需要事务、Outbox、RLS、审计和结构化查询。
- **T：**在 Phase 0 选择足够简单且能验证安全语义的事实库。
- **A：**使用 PostgreSQL 16、SQLAlchemy 2、Alembic；向量索引定位为可重建投影，不引入 Redis/Kafka/向量库。
- **R：**真实 PostgreSQL migration/RLS/integrity tests 通过，依赖面保持可控。
- 【需要本人补充】你是否做过 benchmark 或仅基于需求分析选型。

## 3. Schema 契约：先冻结共同语言

- **S：**多个模块若边开发边改 JSON，会产生隐式兼容问题。
- **T：**建立可执行公共契约与演进规则。
- **A：**使用 Pydantic v2 strict models、强类型 ID、封闭 enum、Schema/Golden 和状态机测试。
- **R：**contract drift 与 compatibility Gate 自动检查；禁止 `Any`/自由 dict。
- 【需要本人补充】最有争议的字段或一次真实 Schema 修改。

## 4. 事件一致性：至少一次而非 exactly-once

- **S：**Worker/Event 可能重复投递，发布失败会造成双写问题。
- **T：**避免重复 Issue/Artifact/外部副作用并支持 replay。
- **A：**引入 idempotency key/fingerprint、append-only Event、Outbox、Event ID 去重和 deterministic projection。
- **R：**duplicate/retry/replay tests 通过；同序列重建同投影。
- 【需要本人补充】是否曾发现具体重复副作用 Bug；没有则不要虚构。

## 5. 大模型接入：离线 Gate 与真实调用分离

- **S：**CI 不能依赖密钥、网络和费用，但 fake provider 不能证明真实 API 可用。
- **T：**同时获得稳定回归和真实 provider 证据。
- **A：**Gateway 使用 fake provider 运行普通 Gate；DeepSeek 评测改为显式 opt-in，记录 hash/usage/cost，不留原文。
- **R：**12 个 synthetic PR 完成真实 Review 验收，普通 Gate 仍离线。
- 【需要本人补充】你如何获取/管理 API 预算以及运行审批过程。

## 6. Prompt Structured Output：缩窄概率边界

- **S：**自由文本 finding 难解析，早期 free-form Patch diff 两次无法应用。
- **T：**让模型输出稳定可校验，并保持验证门禁不变。
- **A：**Prompt manifest 绑定 Schema；Patch 改为返回完整候选源码，再由确定性代码生成 canonical diff。
- **R：**后续 full-flow 生成 2 个候选并成功验证 1 个；未放宽 Patch apply/Policy。
- 【需要本人补充】你定位两次失败的具体调试过程。

## 7. 沙箱安全：不为测试通过降低边界

- **S：**候选代码可能 fork bomb、外传数据或读取凭据。
- **T：**建立本地可自动验证的不可信执行边界。
- **A：**Docker non-root、无网、read-only、cap drop、资源限制，分离 dependency prepare，并加入攻击 fixtures/SBOM/scan。
- **R：**Phase 3 本地安全 Gate 通过；生产 gVisor/rootless 保持未完成状态。
- 【需要本人补充】你最关注的威胁和一次负面测试设计。

## 8. 测试与评测：避免“只让测试变绿”

- **S：**只测缺陷样本或只看总覆盖率会产生虚假质量感。
- **T：**建立 Review 与 Patch 两套可复核证据。
- **A：**加入 clean PR、precision/recall/location；Patch 使用 baseline/F2P/P2P/diff coverage/mutation/flaky 分类。
- **R：**Phase 0～5 Gate 有完整测试记录；同时明确 synthetic 样本不代表生产。
- 【需要本人补充】你亲自编写的 fixture 和发现的 Bug。

## 9. 成本优化：从无界上下文到预算模型

- **S：**全仓 Prompt、多候选验证和重试会放大 token/compute。
- **T：**建立可计算、可拒绝的任务预算。
- **A：**Delta-first Context、token budget、候选上限、实际 usage、P50/P95 和 admission/backpressure 模型。
- **R：**真实 synthetic 调用记录 498/255 microUSD；本地容量报告分离实测与假设。
- 【需要本人补充】没有前后真实成本对比，不能声称下降比例。

## 10. 设计与实现不一致：生产 readiness 诚实分级

- **S：**Phase 5 本地 Gate 通过，但目标生产环境证据仍缺失。
- **T：**避免把文档和模板包装成已上线能力。
- **A：**ADR-0007 将 engineering PASS 与 production NOT_READY/HOLD 分开，列出 rootless/gVisor、签名、DR、告警和容量缺口。
- **R：**发布报告可审计，未执行任何生产部署或外部系统修改。
- 【需要本人补充】你如何向评审者解释“Gate PASS 但不能上线”。

## 使用 STAR 时必须补齐的信息

- 【需要本人补充】项目起止时间和你投入的周期。
- 【需要本人补充】你个人负责的文件、决策和测试。
- 【需要本人补充】真实协作者、评审意见和冲突；若无团队，不要虚构。
- 【需要本人补充】当时可选方案、你做的实验和决策理由。
- 【需要本人补充】除仓库测试外的个人成长或反馈。
