# CodeReview-MAS v2.1 工程落地文档体系与交付计划

> 从“可实施设计稿”推进到“可并行开发、可测试、可部署、可运维”的工程交付规范
> 基线文档：`CodeReview-MAS_升级版详细设计方案_v2.md`
> 文档版本：v2.1
> 文档状态：执行计划
> 更新日期：2026-06-20

---

## 0. 执行摘要

CodeReview-MAS v2.0 已经完成了总体架构、能力型 Worker、事件通信、可信记忆、确定性验证、安全隔离和生产化演进路径的设计。当前主要风险已经不再是“架构是否合理”，而是以下工程鸿沟尚未跨越：

1. 接口契约仍停留在示意级，无法直接生成代码和契约测试。
2. 数据表只有结构摘要，缺少可执行 DDL、索引、RLS 和迁移规范。
3. Worker 缺少逐个定义的输入、输出、权限、错误和幂等语义。
4. 沙箱、Prompt、API、评测和运维尚未形成可复现规范。
5. 版本演进没有统一规则，未来容易出现事件、Prompt、数据库和客户端不兼容。
6. 缺少从 Phase 0 开始持续运行的基准集，无法量化后续升级是否有效。

因此，v2.1 不重新设计系统架构，而是建立一套由 **16 份工程细节文档、机器可校验制品、阶段退出门槛和变更治理流程**组成的落地体系。

目标状态：

```text
架构设计
  → 字段级契约
  → 可生成代码的 Schema
  → 可执行迁移和部署配置
  → 可重复运行的测试与评测
  → 可观测、可回滚、可演练的生产系统
```

### 0.1 核心结论

- P0 的契约、DDL 和事件兼容性是所有开发工作的硬前置条件。
- Worker 契约是 Phase 1 多人并行开发的关键路径。
- Prompt 管理和评测基准必须前移到 Phase 0 启动，不能等功能完成后补建。
- 文档必须采用 Docs-as-Code：与 Schema、DDL、OpenAPI、配置样例和契约测试同时提交。
- 文档完成不能以“文字已写”为标准，必须以“机器制品可生成、示例可执行、验收测试通过”为标准。

---

## 1. 文档目标、边界与读者

### 1.1 目标

本文件用于：

1. 定义 v2.0 后续补充文档的完整清单和交付顺序。
2. 规定每份文档的责任边界、输入、输出和验收标准。
3. 建立各文档之间的依赖关系和阶段门禁。
4. 给出 P0/P1 关键文档的字段级编写要求。
5. 统一文档版本、评审、发布、废弃和归档流程。
6. 让多个开发者或小组能够基于稳定契约并行实现。

### 1.2 不包含的内容

本文件不是以下文档本身：

- 完整 Pydantic 模型源码；
- 完整 PostgreSQL DDL；
- 可直接部署的 Helm Chart；
- 完整 Prompt 内容；
- 完整渗透测试脚本；
- IDE 插件实现。

这些内容将分别作为 16 个交付项产出。本文件是它们的**规划、模板和验收合同**。

### 1.3 主要读者

| 角色 | 关注内容 |
|---|---|
| 技术负责人 | 阶段门禁、依赖、架构一致性、风险 |
| 后端工程师 | Schema、DDL、API、事件、Worker 契约 |
| Agent/LLM 工程师 | Prompt、模型输出 Schema、评测集、回放 |
| 平台工程师 | 沙箱、部署、可观测性、容量、故障演练 |
| 安全工程师 | 威胁模型、隔离、供应链、渗透测试 |
| 数据/评测工程师 | Golden 集、指标、Bootstrap CI、报告 |
| IDE 工程师 | ACP、事件投影、断线续传、前端类型 |

---

## 2. 文档全景与交付节奏

```mermaid
flowchart LR
    subgraph P0["Phase 0：契约地基（1-2 周）"]
        A1["D01 契约与 Schema"]
        A2["D02 数据库 DDL 与索引"]
        A3["D03 事件版本演进"]
        A6["D06 Prompt 管理骨架"]
        A8["D08 评测基线骨架"]
    end

    subgraph P1["Phase 1：MVP 支撑（3-5 周）"]
        B1["D04 Worker 契约"]
        B2["D05 沙箱部署"]
        B3["D06 Prompt 完整规范"]
        B4["D07 API 与 OpenAPI"]
    end

    subgraph P2["Phase 2-3：验证与安全（6-9 周）"]
        C1["D08 评测与回归集"]
        C2["D09 语言适配器"]
        C3["D10 安全与渗透测试"]
        C4["D15 代码智能索引"]
    end

    subgraph P3["Phase 4-5：生产化（持续）"]
        D1["D11 可观测性与告警"]
        D2["D12 成本与容量"]
        D3["D13 部署运维与演练"]
        D4["D14 记忆冲突 SOP"]
        D5["D16 IDE / ACP 集成"]
    end

    P0 --> P1 --> P2 --> P3
```

### 2.1 为什么 D06 和 D08 前移

虽然 Prompt 管理和完整评测文档分别在 P1、P2 完成，但必须从 P0 建立骨架：

- Prompt 从第一次模型调用起就要有 `prompt_id`、版本和输入输出哈希。
- 第一版功能必须在固定样本上产生基线数据，否则后续没有可比较的历史结果。
- 评测需要提前定义埋点，事后无法可靠补出模型、工具、成本和版本信息。
- 回放原则要求 Prompt、策略、模型和工具链版本同时被记录。

---

## 3. 交付物目录约定

建议在仓库内建立以下 Docs-as-Code 结构：

```text
docs/
├── engineering/
│   ├── 00-roadmap/
│   │   └── documentation-delivery-plan.md
│   ├── 01-contracts/
│   │   ├── contract-reference.md
│   │   ├── state-machines.md
│   │   └── examples/
│   ├── 02-database/
│   │   ├── ddl-and-indexes.md
│   │   ├── rls.md
│   │   └── migration-policy.md
│   ├── 03-events/
│   │   └── schema-evolution.md
│   ├── 04-workers/
│   │   ├── worker-contract-overview.md
│   │   ├── change-intelligence-worker.md
│   │   ├── review-worker.md
│   │   ├── issue-judge-worker.md
│   │   ├── patch-synthesis-worker.md
│   │   ├── verification-worker.md
│   │   └── report-memory-worker.md
│   ├── 05-sandbox/
│   │   └── sandbox-deployment.md
│   ├── 06-prompts/
│   │   └── prompt-versioning.md
│   ├── 07-api/
│   │   └── api-openapi.md
│   ├── 08-evaluation/
│   │   └── benchmark-and-regression.md
│   ├── 09-language-adapters/
│   │   └── adapter-specification.md
│   ├── 10-security/
│   │   └── threat-model-and-pentest.md
│   ├── 11-observability/
│   │   └── telemetry-and-alerting.md
│   ├── 12-capacity/
│   │   └── cost-and-capacity.md
│   ├── 13-operations/
│   │   └── deployment-and-game-days.md
│   ├── 14-memory/
│   │   └── invalidation-conflict-runbook.md
│   ├── 15-code-intelligence/
│   │   └── indexing-operations.md
│   └── 16-ide-acp/
│       └── ide-acp-integration.md
├── adr/
└── runbooks/

packages/contracts/
├── models/
├── enums/
├── schemas/                    # 导出的 JSON Schema
└── examples/                   # Golden JSON

openapi/
└── codereview-mas-v2.yaml

migrations/
└── versions/

prompts/
├── manifest.yaml
├── templates/
└── eval_cases/

evals/
├── manifests/
├── datasets/
├── expected/
├── runners/
└── reports/

deploy/
├── sandbox/
├── otel/
└── policies/
```

原则：文字说明、源 Schema、生成制品和测试样例必须在同一变更中更新。

---

## 4. 补充文档总清单

| ID | 文档名称 | 核心内容 | 对应 v2.0 | 优先级 | 完成阶段 | 主要责任角色 |
|---|---|---|---|---|---|---|
| D01 | 契约与 Schema 完整定义 | Command、Event、Artifact、Issue、Patch、Verification 的完整类型和状态机 | §5、§9、§11-13 | P0 | Phase 0 | Backend Lead |
| D02 | 数据库 DDL 与索引设计 | DDL、约束、索引、分区、RLS、迁移、容量 | §17 | P0 | Phase 0 | Data/Backend |
| D03 | 事件 Schema 版本演进 | 兼容规则、Registry、废弃和迁移 | §9.2、§9.5 | P0 | Phase 0 | Platform Lead |
| D04 | Worker 接口契约 | 六类 Worker 的命令、事件、权限、错误、幂等 | §5、§8 | P1 | Phase 1 | Worker Owners |
| D05 | 沙箱与执行环境部署 | Docker/gVisor/Firecracker、网络、配额、warm pool | §14 | P1 | Phase 1 | Platform/Security |
| D06 | Prompt 模板与版本管理 | 模板、版本、不可信上下文、A/B、回归和评审 | §5.3、§19 | P1* | Phase 1 | LLM Lead |
| D07 | API 与 OpenAPI | REST、SSE、Webhook、鉴权、限流、错误码 | §18 | P1 | Phase 1 | API Owner |
| D08 | 评测基准与回归测试集 | 数据集、标注、指标、Bootstrap CI、Golden 维护 | §23 | P2* | Phase 2 | Evaluation Lead |
| D09 | 语言适配器实现规范 | Protocol、Python/TS/Java 工具适配 | §20.1 | P2 | Phase 2 | Language Owners |
| D10 | 安全威胁模型与渗透测试 | Injection、逃逸、投毒、泄露和路径攻击 | §14、§22 | P2 | Phase 3 | Security Lead |
| D11 | 可观测性与告警配置 | OTel、Dashboard、告警、采样、成本质量指标 | §16 | P3 | Phase 4-5 | SRE/Platform |
| D12 | 成本与容量规划 | 成本模型、实例、容量、扩容杠杆 | §18、§19 | P3 | Phase 5 | Platform/FinOps |
| D13 | 部署运维与故障演练 | 双档部署、CI/CD、备份、DLQ、回滚、演练 | §4.2、§22 | P3 | Phase 5 | SRE Lead |
| D14 | 记忆失效与冲突 SOP | 失效、冲突集、人工裁决、supersedes 链 | §10 | P3 | Phase 4 | Memory Owner |
| D15 | 代码智能索引维护 | Tree-sitter/SCIP、增量、失效、重建、置信度 | §7 | P2 | Phase 4 | Code Intel Lead |
| D16 | IDE/ACP 集成与插件开发 | ACP、UI 投影、断线续传、客户端兼容 | §8.3、§18.3 | P3 | Phase 5 | IDE Owner |

`*`：D06、D08 的最终完成阶段不变，但骨架和版本记录必须在 Phase 0 建立。

---

## 5. 文档依赖关系

```mermaid
flowchart TD
    D01["D01 契约与 Schema"] --> D02["D02 数据库 DDL"]
    D01 --> D03["D03 事件版本演进"]
    D01 --> D04["D04 Worker 契约"]
    D01 --> D07["D07 OpenAPI"]
    D01 --> D08["D08 评测基准"]

    D03 --> D04
    D03 --> D07
    D03 --> D11["D11 可观测性"]
    D03 --> D16["D16 IDE / ACP"]

    D04 --> D05["D05 沙箱部署"]
    D04 --> D06["D06 Prompt 管理"]
    D04 --> D09["D09 语言适配器"]
    D04 --> D13["D13 运维演练"]

    D02 --> D14["D14 记忆 SOP"]
    D02 --> D15["D15 索引维护"]

    D05 --> D10["D10 安全测试"]
    D05 --> D12["D12 成本容量"]
    D05 --> D13

    D06 --> D08
    D09 --> D08
    D15 --> D08
    D11 --> D12
    D11 --> D13
    D14 --> D13
```

### 5.1 关键路径

```text
D01 → D03 → D04 → D05 → D10
  └→ D02 → D14
  └→ D07
  └→ D08
```

D01 未稳定前，不应并行编写多个互不兼容的 Worker 模型；D04 未完成前，不应依据口头约定开发 Worker。

### 5.2 可并行项

- D02 与 D03 可在 D01 第一版冻结后并行。
- D05、D06、D07 可在 D04 的公共 Envelope 稳定后并行。
- D09、D10、D15 可在 Phase 2 并行，但共同依赖 D04。
- D11、D12、D13 可并行起草，最终验收需要互相校验。

---

## 6. 统一文档完成标准

任何交付项只有同时满足以下条件才算完成：

### 6.1 内容标准

- 目标、范围、非目标和术语明确。
- 所有接口均有字段级定义，不使用“等”“相关字段”等模糊表述。
- 默认值、取值范围、单位、时区、编码和空值语义明确。
- 成功、失败、部分成功、取消和超时路径均被描述。
- 兼容性、回滚、废弃和迁移方案明确。
- 安全与隐私影响经过评审。

### 6.2 机器制品标准

至少提供该文档适用的机器制品：

- JSON Schema；
- OpenAPI；
- SQL migration；
- YAML/JSON 配置样例；
- Pydantic/TypeScript 生成类型；
- 可运行命令；
- 契约测试或 Golden 样例。

### 6.3 质量标准

- 文档中的所有命令在干净环境执行通过。
- 示例通过 Schema 校验。
- 版本号和源文件可追溯。
- CI 检查无断链、无重复 ID、无生成制品漂移。
- 至少一名实现方和一名消费方共同评审接口文档。
- 对高风险文档完成安全或 SRE 评审。

### 6.4 Definition of Done 模板

```yaml
document_id: D01
status: accepted
source_path: docs/engineering/01-contracts/contract-reference.md
machine_artifacts:
  - packages/contracts/schemas/review-issue-v1.json
  - packages/contracts/examples/review-issue.accepted.json
validation:
  schema_examples_passed: true
  generated_types_clean: true
  contract_tests_passed: true
reviews:
  producer_owner: approved
  consumer_owner: approved
  security: approved_if_required
version: 1.0.0
accepted_at: 2026-07-01T10:00:00Z
```

---

## 7. D01：契约与 Schema 完整定义文档

### 7.1 目标

将 v2.0 中的示意模型转化为单一事实源，使 Worker、API、数据库、前端和测试能够从同一契约生成代码或执行校验。

### 7.2 必须覆盖的对象

#### 公共对象

- `TenantId`、`RepositoryId`、`TaskId`、`ArtifactId` 等强类型 ID；
- `RepositoryRef`、`CommitRef`、`CodeLocation`、`SymbolRef`；
- `ArtifactRef`、`TraceContext`、`Budget`、`Deadline`；
- `ModelInvocationRef`、`ToolInvocationRef`；
- `ErrorDetail`、`RetryAdvice`。

#### 通信对象

- `CommandEnvelope`；
- `EventEnvelope`；
- 每种具体 Command；
- 每种成功、失败、部分成功 Event；
- `HeartbeatEvent`、`CancellationRequestedEvent`。

#### 领域对象

- `ReviewIssue`；
- `Evidence`；
- `PatchCandidate`；
- `TestPlan`、`TestTransition`；
- `VerificationResult`、各类 `CheckResult`；
- `PolicyDecision`；
- `MemoryRecord`、`ConflictSet`。

### 7.3 字段级定义要求

每个字段必须记录：

| 属性 | 说明 |
|---|---|
| 名称 | 稳定的 snake_case wire name |
| 类型 | 精确类型及嵌套结构 |
| 必填 | 必填、可选或条件必填 |
| 默认值 | 无默认时明确写 `none` |
| 约束 | 长度、范围、正则、集合大小 |
| 单位 | ms、seconds、bytes、USD 等 |
| 语义 | 业务含义和空值含义 |
| 来源 | 谁产生该字段 |
| 消费方 | 谁读取该字段 |
| 敏感级别 | public、internal、confidential、secret |
| 版本 | introduced、deprecated、removed |

### 7.4 枚举与状态机

所有枚举必须穷举，禁止运行时接受任意字符串。

示例：Issue 状态转换。

| 当前状态 | 允许下一状态 | 禁止示例 |
|---|---|---|
| `hypothesis` | `grounded`、`rejected` | 直接 `fixed` |
| `grounded` | `accepted`、`rejected`、`human_review` | 回到 `hypothesis` |
| `accepted` | `fixed`、`rejected`、`human_review` | 直接删除 |
| `human_review` | `accepted`、`rejected` | 自动 `fixed` |
| `fixed` | 终态；新证据需创建新修订 | 回到 `accepted` |
| `rejected` | 终态；重新开启需创建修订 | 直接 `fixed` |

状态转换由领域服务执行，不允许数据库客户端任意更新状态字段。

### 7.5 跨对象完整性

至少定义：

- `Issue.evidence_refs[]` 必须引用存在且租户一致的 Artifact/Evidence。
- `PatchCandidate.issue_id` 必须引用同一任务的 Issue。
- `VerificationResult.candidate_id` 必须引用相同 `base_sha` 的候选。
- `PolicyDecision.verification_result_ids[]` 必须全部属于同一任务。
- `MemoryRecord.source_artifact_ids[]` 不得跨租户。
- 任何 `ArtifactRef.content_hash` 与存储内容不一致时拒绝读取。

### 7.6 JSON Schema 生成

规范要求：

```text
Pydantic source model
  → JSON Schema Draft 2020-12
  → checked-in schema artifacts
  → TypeScript types / clients
  → producer & consumer contract tests
```

CI 必须检测生成制品漂移：源模型变化但 JSON Schema 未更新时失败。

### 7.7 Golden 示例

每个顶级对象至少包含：

1. 最小合法样例；
2. 完整合法样例；
3. 至少一个预期非法样例；
4. 涉及状态机时包含合法和非法转换样例。

### 7.8 验收标准

- 所有对象可导出 JSON Schema。
- Golden 合法样例全部通过，非法样例全部失败。
- Python 和 TypeScript 生成类型可编译。
- 状态机有自动化转换测试。
- 引用完整性有集成测试。
- 未定义字符串枚举和无约束 `dict` 的数量为 0；确需扩展字段时使用显式 `extensions`。

---

## 8. D02：数据库 DDL 与索引设计文档

### 8.1 目标

将 v2.0 数据模型转化为可部署、可迁移、可隔离和可估算容量的 PostgreSQL Schema。

### 8.2 必备章节

1. PostgreSQL 与扩展版本。
2. Schema/namespace 规划。
3. 全量 DDL 和对象注释。
4. 主键、外键、唯一、检查约束。
5. BTree、GIN、HNSW 等索引及理由。
6. 分区和归档策略。
7. RLS 和服务角色。
8. Alembic 迁移规范。
9. 备份、恢复和数据保留。
10. 容量模型和压测计划。

### 8.3 约束要求

- ID 统一使用 UUID/ULID 中的一种，并记录排序性质。
- 时间统一为 `TIMESTAMPTZ`，应用层使用 UTC。
- 状态字段使用约束或引用表，不允许无约束文本。
- 金额使用定点数或最小货币单位，不使用 float。
- `content_hash` 指明算法并验证格式。
- 删除语义明确：restrict、cascade、soft delete 或 retention delete。

### 8.4 索引计划

至少评估：

| 表 | 候选索引 | 目的 |
|---|---|---|
| `task_events` | `(task_id, sequence)` BTree | 任务内顺序读取与回放 |
| `task_events` | `(created_at)` BRIN/BTree | 保留和时间范围查询 |
| `issues` | `(task_id, fingerprint)` UNIQUE | 任务内去重 |
| `issues` | `(tenant_id, repo_id, fingerprint)` | 历史问题查询 |
| `artifacts` | `(tenant_id, content_hash)` UNIQUE | 内容寻址去重 |
| `memories` | `subject_fingerprints` GIN | 符号/主题过滤 |
| `memories` | embedding HNSW | 向量近邻检索 |
| `verification_runs` | `(candidate_id, started_at desc)` | 候选验证历史 |

文档必须包含 `EXPLAIN (ANALYZE, BUFFERS)` 的目标查询样例，不仅给出索引名称。

### 8.5 分区策略

优先对增长最快且按时间保留的数据评估分区：

- `task_events`：按月或按租户+时间分区；
- `telemetry_exports`：尽量不存业务 PostgreSQL；
- `artifact metadata`：通常无需早期分区；
- 大型二进制内容不进入数据库，存对象存储。

分区必须基于容量数据决定，MVP 不为了“先进”预先引入过度分区。

### 8.6 RLS 策略

每张租户表必须：

- 含非空 `tenant_id`；
- 启用并强制 RLS；
- 定义读写策略；
- 禁止应用角色绕过 RLS；
- 提供跨租户负面测试。

服务内部通过事务级 session context 设置 tenant，连接池归还前必须清理。

### 8.7 迁移规范

```text
YYYYMMDD_HHMM_<ticket>_<short_description>.py
```

要求：

- expand/contract 两阶段兼容迁移；
- 大表新增非空列不得一次性锁表回填；
- 回填任务可恢复、有进度和限速；
- destructive migration 必须有备份和显式批准；
- downgrade 不可行时必须写恢复方案，而不是提供虚假 downgrade；
- 迁移在生产规模快照上做耗时测试。

### 8.8 容量估算

文档至少给出以下变量：

```text
E = 单任务事件数
A = 单任务 Artifact 数
M = Artifact 元数据平均字节
J = 事件 JSONB 平均字节
T = 单租户月任务数
R = 保留月数

monthly_db_bytes ≈ T * (E * J + A * M + relational_rows)
```

对象存储容量单独计算，不与数据库元数据混合。

### 8.9 验收标准

- 干净数据库可一次升级到最新版本。
- 前一版本可滚动升级且应用兼容。
- RLS 跨租户测试通过。
- 核心查询命中预期索引。
- 迁移、回填和恢复演练有记录。
- 30 天/12 个月容量估算可由参数重算。

---

## 9. D03：事件 Schema 版本演进与兼容性策略

### 9.1 目标

保证旧 Worker、新 Worker、API、事件投影和 IDE 客户端可以在滚动升级期间安全协作。

### 9.2 版本维度

必须区分：

| 版本 | 示例 | 含义 |
|---|---|---|
| 事件类型版本 | `codereview.issue.grounded.v1` | wire 语义大版本 |
| Schema 制品版本 | `1.4.2` | 同一 wire 大版本内的 Schema 发布 |
| Workflow 版本 | `review-workflow-3` | DAG 与重试语义 |
| Producer 版本 | `issue-judge@2.3.0` | 生产方实现 |
| Consumer 版本 | `projection@1.8.0` | 消费方实现 |

不得用一个 `schema_version` 同时表示所有版本。

### 9.3 兼容性规则

#### 向后兼容变更

- 新增可选字段且消费者忽略未知字段；
- 扩展非封闭的 `extensions`；
- 放宽数值上限，但不能改变单位；
- 新增独立事件类型。

#### 破坏性变更

- 删除或重命名字段；
- 修改字段类型、单位、时区或语义；
- 将可选字段改为必填；
- 收窄枚举导致旧值非法；
- 更改同名事件的幂等或顺序语义。

破坏性变更必须发布新的事件类型大版本。

### 9.4 Schema Registry

Registry 至少记录：

- event type；
- JSON Schema；
- schema artifact version；
- producer/consumer owners；
- compatibility mode；
- introduced/deprecated/sunset 日期；
- 示例和迁移说明。

MVP 可使用 Git 仓库中的 Schema 目录和 CI 兼容性检查，不必先部署独立 Registry 服务。

### 9.5 双写与迁移

破坏性升级采用：

```text
发布 v2 consumer
  → producer 双写 v1/v2
  → 观察 v2 消费完整性
  → 停止新 v1 consumer
  → 停止 v1 producer
  → 到期后归档 v1
```

事件不能原地修改。历史回放需要明确选择原始事件或迁移后的派生流。

### 9.6 验收标准

- CI 能判断 Schema 变更是否兼容。
- 每个事件类型有 owner 和消费者清单。
- 滚动升级测试覆盖 N-1 与 N 共存。
- 废弃事件有时间表和使用量监控。
- 回放器能够处理所有处于保留期内的事件版本。

---

## 10. D04：Worker 接口契约详细文档

### 10.1 文档拆分

建议一个总览加六份独立文档：

1. Change Intelligence Worker；
2. Review Worker；
3. Issue Judge Worker；
4. Patch Synthesis Worker；
5. Verification Worker；
6. Report & Memory Worker。

### 10.2 每个 Worker 的固定模板

```markdown
# <Worker Name> Contract

## Purpose / Non-goals
## Consumed Commands
## Produced Events
## Input and Output Artifacts
## Preconditions
## Postconditions
## Allowed Tools and Versions
## Filesystem / Network / Secret Permissions
## Timeout and Resource Budget
## Idempotency Strategy
## Heartbeat and Lease
## Retry Matrix
## Error Codes
## Cancellation Semantics
## Observability Attributes
## Contract Examples
## Contract Tests
```

### 10.3 输入 Command 要求

每个命令必须包含：

- `command_id`；
- `task_id`；
- `idempotency_key`；
- `attempt`；
- `deadline`；
- `lease_seconds`；
- `trace_context`；
- `workflow_version`；
- `input_artifact_refs`；
- 资源和成本预算。

幂等键必须由稳定业务输入构造，不能使用每次重试都变化的时间戳。

### 10.4 输出 Event 要求

每个 Worker 至少定义：

- `Started`；
- `Progressed` 或 heartbeat；
- `Completed`；
- `PartiallyCompleted`（适用时）；
- `Failed`；
- `Cancelled`。

成功事件只引用已提交的 Artifact。先发事件后写 Artifact 是非法顺序。

### 10.5 错误分类

| 类别 | 例子 | 处理 |
|---|---|---|
| Transient | 对象存储超时、短暂模型限流 | 指数退避重试 |
| Resource | 内存、磁盘、token 预算不足 | 调整预算或人工处理 |
| InvalidInput | Schema 错、引用不存在 | 不重试，进入失败/人工 |
| PolicyDenied | 网络、路径、工具权限被拒 | 不重试，记录安全事件 |
| ToolFailure | 编译器崩溃、扫描器异常 | 按工具错误矩阵处理 |
| DomainFailure | Patch 不可应用、测试回归 | 正常业务结果，不视为基础设施故障 |
| Cancelled | 用户或工作流取消 | 停止副作用并确认取消 |

### 10.6 超时和重试

每个 Worker 必须区分：

- 调用超时；
- 空闲 heartbeat 超时；
- 总 wall-clock deadline；
- 最大尝试次数；
- 重试是否需要新沙箱；
- 迟到结果处理。

默认退避建议写成可配置策略，而不是散落在代码中。

### 10.7 权限清单

| Worker | 仓库 | 工作区写 | 网络 | 模型 | 执行代码 | 写长期记忆 |
|---|---:|---:|---:|---:|---:|---:|
| Change Intelligence | 只读 | 否 | 默认否 | 可选 | 否 | 否 |
| Review | 只读 | 否 | 工具 allowlist | 是 | 否 | 否 |
| Issue Judge | Artifact 只读 | 否 | 否 | 是 | 否 | 否 |
| Patch Synthesis | 基线只读 | 独立 worktree | 默认否 | 是 | 仅受控编辑 | 否 |
| Verification | 快照只读 | 沙箱内 | 默认否 | 通常否 | 是 | 否 |
| Report & Memory | Artifact 只读 | 否 | 否 | 是 | 否 | 受控写 |

### 10.8 验收标准

- 六类 Worker 均有独立契约。
- producer/consumer 契约测试通过。
- 重复 Command 不产生重复副作用。
- heartbeat、租约、取消和迟到结果有集成测试。
- 所有错误码可映射到明确重试策略。
- 权限测试证明 Worker 不能访问未授权资源。

---

## 11. D05：沙箱与执行环境部署文档

### 11.1 必须覆盖

- rootless Docker 基线；
- gVisor `runsc` 生产档；
- Firecracker 的适用边界和可选实现；
- 基础镜像、工具链镜像和项目层缓存；
- seccomp、AppArmor/SELinux、capability、user namespace；
- deny-all 网络及依赖准备 allowlist；
- cgroup、PID、磁盘、wall-time 配额；
- warm pool、回收、污点检测；
- SBOM、签名、镜像 digest；
- 逃逸和异常行为监控。

### 11.2 镜像供应链

```text
pinned base image digest
  → install locked toolchain
  → remove package caches and credentials
  → generate SBOM
  → vulnerability scan
  → sign image
  → publish immutable digest
  → record digest in VerificationResult
```

### 11.3 依赖准备与测试隔离

依赖准备阶段和测试阶段使用不同权限：

| 阶段 | 网络 | 文件系统 | 凭据 | 产出 |
|---|---|---|---|---|
| Dependency Prepare | allowlist | 可写缓存 | 只读短期镜像源 token | 锁定依赖层 |
| Build/Test | deny-all | task workspace | 无云/CI 密钥 | 测试与日志 Artifact |

### 11.4 Warm Pool

文档需定义：

- 按语言/镜像的预热数量；
- 最大空闲时间；
- 每次任务后销毁还是安全清理；
- 镜像版本变化时的淘汰；
- 污点检测失败后的强制销毁；
- warm hit rate 和冷启动指标。

默认不复用执行过不可信代码的可写层。

### 11.5 验收标准

- 不可信任务无法读取宿主文件和平台密钥。
- 测试阶段无法访问公网。
- CPU、内存、PID、磁盘和 wall-time 限制有效。
- 镜像有 SBOM、扫描结果、签名和 digest。
- 典型 Python 项目在三种隔离档位有兼容性记录。
- 逃逸、路径越界和异常 syscall 测试进入 CI/定期演练。

---

## 12. D06：Prompt 模板与版本管理规范

### 12.1 Prompt 不是运行时散落字符串

每个 Prompt 必须拥有：

```yaml
prompt_id: review.correctness.python
version: 2.3.0
owner: llm-platform
input_schema: context-pack-v1
output_schema: review-hypotheses-v2
template_hash: sha256:...
compatible_model_profiles:
  - review_fast
  - review_deep
eval_suite: evals/review-correctness-v3.yaml
status: active
```

### 12.2 版本规则

- PATCH：措辞优化，不改变输入输出语义；
- MINOR：新增可选能力或兼容字段；
- MAJOR：任务语义、输入或输出契约破坏性变化。

Prompt 版本和模型版本必须分别记录。

### 12.3 不可信上下文

模板必须清晰分隔：

- system policy；
- developer/workflow instruction；
- trusted tool facts；
- untrusted repository content；
- untrusted user/PR text。

模型输出不得直接触发高权限工具；工具请求仍需策略校验。

### 12.4 变更流程

```text
Prompt change proposal
  → schema validation
  → offline regression
  → security injection suite
  → paired comparison + CI
  → reviewer approval
  → canary traffic
  → quality/cost observation
  → promote or rollback
```

### 12.5 验收标准

- 生产调用的 Prompt 均可通过 ID 和版本还原。
- 所有 Prompt 有 owner、Schema 和评测集。
- Prompt 变更在 Golden 集上运行。
- A/B 分流按任务稳定哈希，不因重试换组。
- Prompt Injection 回归用例通过。
- 旧任务回放时能够获取保留期内的旧模板。

---

## 13. D07：API 接口与 OpenAPI 规范文档

### 13.1 覆盖范围

- Review 创建、查询、取消、重试、批准和拒绝；
- Issue、候选 Patch、验证和报告查询；
- Artifact 授权下载；
- SSE 事件流和断线续传；
- GitHub/GitLab Webhook；
- 健康、就绪和版本端点；
- 鉴权、RBAC、限流和审计。

### 13.2 幂等语义

写操作必须定义：

- `Idempotency-Key` 格式和作用域；
- key 保留时间；
- 相同 key 不同请求体的错误行为；
- 返回首次响应还是当前资源；
- Webhook delivery ID 的去重。

### 13.3 错误格式

统一使用结构化问题详情，例如：

```json
{
  "type": "https://errors.codereview-mas.dev/invalid-state-transition",
  "title": "Invalid state transition",
  "status": 409,
  "code": "REVIEW_STATE_CONFLICT",
  "detail": "completed review cannot be cancelled",
  "instance": "/api/v2/reviews/rev_123",
  "trace_id": "...",
  "retryable": false
}
```

### 13.4 SSE

必须定义：

- `id`、`event`、`data` 字段；
- `Last-Event-ID` 或 `after` 恢复；
- 心跳；
- 客户端落后和保留期超限处理；
- 权限变化后的断开；
- 事件版本映射。

### 13.5 验收标准

- OpenAPI 可生成 Python/TypeScript 客户端。
- 所有例子通过请求/响应 Schema 校验。
- 幂等、限流、认证和状态冲突有集成测试。
- SSE 断线续传无重复或遗漏的可见事件。
- Webhook 签名、重放和乱序场景有测试。

---

## 14. D08：评测基准与回归测试集构建文档

### 14.1 从 Phase 0 开始的最小基线

Phase 0 即建立：

- 20～50 个小型 Golden 用例；
- 至少 20% 的无缺陷 PR，用于误报测量；
- 统一运行 manifest；
- Prompt、模型、工具、策略、成本和时延记录；
- 第一份基线报告。

### 14.2 数据集构成

| 子集 | 目的 |
|---|---|
| SWE-bench Verified 选定子集 | Issue-to-Patch 定位和修复 |
| 自建真实缺陷 PR | PR 级 review precision/recall |
| 无缺陷/仅重构 PR | 误报率 |
| Security cases | 安全发现和修复 |
| Prompt Injection repos | 上下文攻击防护 |
| Flaky repos | 不确定结果处理 |
| Large diff / rename cases | 增量索引和影响分析 |
| Sandbox abuse cases | 安全隔离 |

### 14.3 自建 PR 标注

每个样本至少记录：

- base/head commit；
- 变更类型；
- 真实 Issue 列表；
- Issue 类别、严重度和精确位置；
- 是否由本次变更新增；
- 接受的证据类型；
- 可接受 Patch 的行为约束；
- fail-to-pass 和 pass-to-pass 测试；
- 无缺陷样本的确认人；
- 标注者和复核者一致性。

### 14.4 指标定义

```text
precision = accepted_true_issues / all_published_issues
recall = detected_ground_truth_issues / all_ground_truth_issues
false_positive_rate = false_issues / all_published_issues
patch_success = hard_gate_passed_candidates / generated_candidates
```

位置匹配、类别匹配和重复 Issue 的计分规则必须写清，不能靠人工临时判断。

### 14.5 Bootstrap 置信区间

推荐默认：

- 对同一数据集上的版本比较使用配对 Bootstrap；
- 重采样 10,000 次；
- 95% percentile CI；
- 按 PR/任务作为采样单位，避免同一 PR 的多个 Issue 被当作独立样本；
- 固定并记录随机种子；
- 同时报告点估计、置信区间和样本量。

显著性门禁示例：

```text
precision_delta_ci_lower >= -1 percentage point
and actionable_issues_per_pr_delta_ci_lower >= 0
and cost_p95_increase <= approved_budget
```

阈值由产品目标批准，不应直接复制示例。

### 14.6 Golden 维护

- 数据集和 expected output 均版本化。
- 真实语义改变时通过评审更新 expected，不允许“为了让新版本通过”随意改答案。
- 失败样本自动进入 triage 队列。
- 每个用例有 owner、来源许可和敏感信息检查。
- 线上人工反馈可提名进入回归集，但必须完成去标识和复核。

### 14.7 验收标准

- 基准集 manifest 可在干净环境一键运行。
- 指标脚本有单元测试和手算对照。
- Bootstrap CI 可复现。
- 至少保存一个发布基线。
- 模型、Prompt、工具或策略升级必须自动产生对比报告。
- 无缺陷 PR 的误报率成为发布门禁，而非仅展示指标。

---

## 15. D09：语言适配器实现规范

### 15.1 必须定义

- Language detection；
- 文件分类和忽略规则；
- parser/symbol index；
- build/test/coverage/mutation plan；
- static analyzer adapters；
- 错误规范化；
- 工具版本和环境镜像；
- 能力声明和降级行为。

### 15.2 能力协商

适配器必须显式声明：

```json
{
  "language_id": "python",
  "adapter_version": "1.2.0",
  "capabilities": {
    "syntax_parse": true,
    "precise_references": false,
    "branch_coverage": true,
    "mutation_testing": true,
    "property_testing": true
  }
}
```

系统不能在不支持 precise reference 时伪装成高置信调用图。

### 15.3 验收标准

- Python reference adapter 完整实现。
- TypeScript/Java 至少完成 capability matrix 和 PoC。
- 同一工具输出被规范化为统一 CheckResult。
- 适配器有契约测试和样例仓库。
- 工具缺失时返回明确降级状态，不静默跳过门禁。

---

## 16. D10：安全威胁模型与渗透测试计划

### 16.1 方法

按资产、信任边界、攻击面和滥用案例组织，而不是只列安全工具。

### 16.2 用例库

至少包含：

- README/代码注释 Prompt Injection；
- 指示模型读取 secret 或访问网络；
- zip-slip、tar 路径穿越；
- 软链接逃出 workspace；
- Git submodule 指向恶意位置；
- 依赖安装脚本外传环境变量；
- fork bomb、磁盘填满、内存炸弹；
- 容器 capability、procfs、socket 滥用；
- Artifact MIME/文件名欺骗；
- Webhook 重放和签名绕过；
- 跨租户 IDOR；
- 记忆污染和冲突隐藏。

### 16.3 验收标准

- 威胁有 owner、缓解措施和验证测试。
- 高风险用例进入自动化安全回归。
- 沙箱逃逸测试在隔离环境定期运行。
- 密钥扫描证明日志、Trace、Artifact 无平台密钥。
- 发现问题有严重度、修复时限和复测流程。

---

## 17. D11：可观测性与告警配置文档

### 17.1 产出

- OTel Collector 配置；
- Trace/Metric/Log 属性字典；
- 数据脱敏和采样规则；
- 质量、成本、延迟、安全 Dashboard；
- 告警规则和 runbook 链接；
- SLO 和 error budget。

### 17.2 建议告警类别

| 类别 | 示例 |
|---|---|
| 可用性 | 创建任务失败率、Worker heartbeat 丢失 |
| 时延 | 任务 P95、沙箱冷启动 P95 |
| 队列 | command lag、DLQ 增长 |
| 数据 | 投影落后、Artifact 引用缺失 |
| 质量 | precision 下降、human override 上升 |
| 成本 | 每任务成本 P95 超预算、token 激增 |
| 安全 | 网络策略拒绝、路径越界、异常 syscall |

### 17.3 验收标准

- 每个告警都有 owner、严重度和 runbook。
- Trace 可从 Review 跳转到 Worker、模型、工具和 Artifact。
- 敏感字段不进入可观测系统。
- 采样策略不会丢失失败、安全和高成本任务。
- 告警通过演练验证，不仅存在于配置文件。

---

## 18. D12：成本与容量规划文档

### 18.1 成本组成

```text
total_cost = model_input
           + model_output
           + sandbox_compute
           + static_analysis_compute
           + storage
           + telemetry
           + egress
           + idle_warm_pool
```

### 18.2 Worked Example 要求

必须给出一个可重算实例，例如：

```text
PR：4 个文件、200 行 diff、12 个影响符号
模式：balanced
审查策略：correctness + security
Patch 候选：3
测试：基线 4 分钟，候选各 5 分钟
模型：按 profile 的输入/输出 token 单价
```

文档需计算低、中、高三档，而不是给一个虚假的精确数字。所有单价作为配置输入并记录日期。

### 18.3 容量杠杆

- 上下文预算；
- Review strategy 数量；
- Patch 候选数；
- 变异测试范围；
- 沙箱并发和 warm pool；
- 模型路由与缓存；
- 事件和 Artifact 保留期。

### 18.4 验收标准

- 成本模型可由表格或脚本重算。
- 至少包含 P50/P95 任务形态。
- 明确服务限额和队列背压策略。
- 给出单租户和系统级容量上限。
- 扩容、降级和拒绝新任务的触发条件明确。

---

## 19. D13：部署运维与故障演练手册

### 19.1 双档部署

#### MVP

- 单区域；
- FastAPI + LangGraph；
- PostgreSQL；
- 本地/MinIO Artifact；
- Redis 可选；
- rootless Docker。

#### Production

- 多副本控制面；
- Durable Workflow；
- 持久消息系统；
- PostgreSQL HA；
- S3 兼容对象存储；
- gVisor/microVM；
- OTel 和集中告警。

### 19.2 Runbook

至少包含：

- Worker 大面积超时；
- 消息堆积；
- DLQ 持续增长；
- PostgreSQL 故障；
- Artifact Store 不可用；
- Schema 发布回滚；
- Prompt/模型质量回退；
- 沙箱镜像漏洞紧急替换；
- 记忆污染；
- 租户数据泄露疑似事件。

### 19.3 演练

每次演练记录：假设、注入、预期、观测、实际、恢复时间、缺口和行动项。

### 19.4 验收标准

- 备份恢复达到声明的 RPO/RTO。
- DLQ 任务可检查、重放和丢弃，且有审计。
- 发布可按组件和 Schema 回滚。
- 至少完成数据库、消息、Artifact、Worker 和沙箱五类演练。
- Runbook 链接出现在对应告警中。

---

## 20. D14：记忆失效与冲突处理操作手册

### 20.1 自动判定

| 变化 | 处理 |
|---|---|
| 内容哈希不变 | 保持 current |
| 实现变化但契约未变 | needs_revalidation |
| 符号删除/重命名 | stale 或迁移指纹 |
| API/业务契约变化 | stale，禁止自动注入 |
| 新证据与旧事实矛盾 | 创建 conflict set |
| 人工规则被替代 | 建立 supersedes 链 |

### 20.2 Conflict SOP

```text
detect conflict
  → freeze automatic retrieval for the subject
  → collect sources and validity ranges
  → assign human owner
  → accept one / scope both / reject both
  → update supersedes and validity
  → rebuild derived indexes
  → audit affected past/future tasks
```

### 20.3 验收标准

- 冲突事实不会静默注入 Prompt。
- 人工裁决有身份、理由和来源记录。
- supersedes 链无环并可查询。
- 失效后向量和 BM25 派生索引同步更新。
- 可列出受某次错误记忆影响的任务范围。

---

## 21. D15：代码智能索引构建与维护文档

### 21.1 内容

- Tree-sitter grammar 和版本；
- SCIP/LSP indexer 选型；
- symbol identity 和 rename 处理；
- 内容哈希缓存；
- 增量索引事件；
- `parser_version` 失效；
- 全量重建和双索引切换；
- 调用图来源和 confidence；
- 索引质量评测。

### 21.2 置信度

调用边至少记录：

- `resolution_method`；
- `confidence`；
- `source_location`；
- `target_symbol` 或 unresolved expression；
- indexer version。

### 21.3 验收标准

- 修改单文件只重建必要分片。
- parser 升级可触发可控重建。
- 新旧索引可并行校验后原子切换。
- 精确引用和启发式调用边可区分。
- 典型仓库有 index time、size、recall@K 基线。

---

## 22. D16：IDE/ACP 集成与插件开发文档

### 22.1 内容

- ACP 协议版本和 capability 协商；
- Review Task 到 IDE session 的映射；
- Issue、Patch、验证进度到 UI 的投影；
- Artifact 的按需加载；
- SSE/ACP 断线续传；
- 多工作区和多仓库；
- 本地未提交改动的快照语义；
- 用户批准、拒绝和编辑 Patch；
- 隐私和遥测开关。

### 22.2 UI 状态映射

文档必须定义事件到 UI 的确定映射，不能由客户端猜测：

| 事件 | UI 行为 |
|---|---|
| `review.started` | 创建任务卡片 |
| `issue.accepted` | 添加可定位诊断 |
| `patch.candidate.completed` | 展示候选 diff |
| `verification.progressed` | 更新验证步骤 |
| `policy.decision.completed` | 展示最终决策和审批操作 |
| `review.cancelled` | 停止进度并保留已有结果 |

### 22.3 验收标准

- 客户端和服务端进行协议/能力协商。
- 断线恢复后 UI 投影一致。
- 同一事件不会产生重复诊断。
- 本地脏工作区不会与远端 commit 混淆。
- 用户操作有幂等和审计记录。

---

## 23. 分阶段交付计划

### 23.1 Phase 0：契约地基（第 1～2 周）

#### 必须完成

- D01 v1.0；
- D02 v1.0；
- D03 v1.0；
- D06 manifest/版本骨架；
- D08 最小 Golden 集和基线 runner；
- Schema、DDL、事件和样例 CI。

#### 建议节奏

| 时间 | 工作 |
|---|---|
| Day 1-2 | 领域对象和 ID/枚举盘点，确定 owner |
| Day 3-4 | 公共 Envelope、Issue/Patch/Verification Schema |
| Day 5 | 状态机与 Golden 示例评审 |
| Day 6-7 | DDL、索引、RLS、事件兼容规则 |
| Day 8 | Schema 生成、迁移、回放 PoC |
| Day 9 | 跨租户、兼容性和状态机测试 |
| Day 10 | Phase Gate 评审和 v1.0 冻结 |

#### Phase 0 退出门槛

```text
同一事件序列可以重建同一任务投影；
所有 P0 Schema 示例通过校验；
数据库可从空库迁移并通过 RLS 测试；
N-1/N 事件兼容测试通过；
最小评测集已产生可重复基线。
```

### 23.2 Phase 1：Python PR Review MVP（第 3～5 周）

#### 必须完成

- D04 六类 Worker 契约；
- D05 rootless Docker 基线；
- D06 Prompt 完整规范；
- D07 OpenAPI；
- 契约驱动的 Python/TypeScript 类型生成。

#### Phase 1 退出门槛

- Worker 可独立部署并通过契约测试。
- 重复命令不会产生重复副作用。
- Python PR 可完成 diff → Issue → Report。
- 生产调用可还原 Prompt/模型/工具版本。
- API 幂等、SSE 恢复和 Webhook 签名测试通过。

### 23.3 Phase 2～3：候选 Patch、验证与安全（第 6～9 周）

#### 必须完成

- D08 完整评测体系；
- D09 Python 适配器和多语言能力矩阵；
- D10 威胁模型与自动化安全集；
- D15 索引构建规范；
- fail-to-pass、pass-to-pass、diff coverage、sandbox abuse 测试。

#### Phase 2～3 退出门槛

- 候选 Patch 有完整 baseline 和验证链。
- 发布比较包含配对 Bootstrap CI。
- 未知仓库无法接触宿主凭据和公网。
- 索引升级和增量重建可演练。
- Prompt Injection 与路径攻击回归通过。

### 23.4 Phase 4～5：生产化（持续）

#### 必须完成

- D11～D14、D16；
- D15 生产维护部分；
- SLO、告警、容量、备份、演练和 IDE 集成。

#### Phase 4～5 退出门槛

- 关键告警全部有已演练 runbook。
- 成本和容量模型能解释 P95 任务。
- 备份恢复达到声明 RPO/RTO。
- 记忆冲突不会静默污染上下文。
- IDE 断线续传和协议协商通过。

---

## 24. 责任分配建议

```mermaid
flowchart LR
    TL["Tech Lead"] --> D01["D01 / D03 / Phase Gates"]
    BE["Backend Lead"] --> D02["D02 / D07"]
    WO["Worker Owners"] --> D04["D04"]
    PE["Platform Engineer"] --> D05["D05 / D11 / D13"]
    LE["LLM Engineer"] --> D06["D06"]
    EE["Evaluation Engineer"] --> D08["D08"]
    LA["Language Owners"] --> D09["D09 / D15"]
    SE["Security Engineer"] --> D10["D10"]
    FO["FinOps / Platform"] --> D12["D12"]
    MO["Memory Owner"] --> D14["D14"]
    IDE["IDE Engineer"] --> D16["D16"]
```

### 24.1 双方评审原则

接口文档至少需要：

- 一个生产方 owner；
- 一个消费方 owner；
- 涉及安全时增加 Security；
- 涉及生产运行时增加 SRE；
- 涉及模型行为时增加 Evaluation。

单方编写和批准自己的接口不满足完成标准。

---

## 25. 文档版本与变更治理

### 25.1 状态

```text
draft → review → accepted → active → deprecated → archived
```

### 25.2 版本

- 文档版本描述文字规范的演进。
- Schema、OpenAPI、Prompt、事件和数据库迁移分别拥有自己的版本。
- 文档不能用“v2.1”替代所有制品版本。

### 25.3 RFC/ADR 门槛

以下变更需要 RFC 或 ADR：

- 破坏性 Schema/事件变更；
- 新增高权限工具；
- 沙箱信任边界变化；
- RLS/租户模型变化；
- 评测主指标或发布门禁变化；
- 记忆写入资格变化；
- Prompt 输出语义的大版本变化。

### 25.4 废弃

废弃必须包含：

- 替代方案；
- 最后支持版本；
- 消费者清单；
- 迁移步骤；
- 使用量监控；
- sunset 日期；
- 回滚窗口。

---

## 26. CI 与自动化检查

文档仓库的 CI 至少执行：

```text
markdown lint / link check
JSON Schema validation
Pydantic → JSON Schema drift check
OpenAPI lint and client generation
SQL migration smoke test
RLS negative tests
event compatibility check
prompt manifest validation
Golden example validation
eval runner smoke test
Mermaid syntax validation
generated artifact clean-tree check
```

### 26.1 PR 检查矩阵

| 变更路径 | 必须触发 |
|---|---|
| `packages/contracts/**` | Schema、类型生成、契约测试、兼容检查 |
| `migrations/**` | 升降级/恢复测试、锁表风险检查 |
| `prompts/**` | Prompt 回归、安全集、成本对比 |
| `openapi/**` | lint、breaking-change、client build |
| `deploy/sandbox/**` | 镜像构建、SBOM、漏洞和隔离测试 |
| `evals/**` | manifest、指标和 Bootstrap 测试 |
| `docs/engineering/**` | link、示例引用、owner 和版本检查 |

---

## 27. 风险与控制措施

| 风险 | 结果 | 控制措施 |
|---|---|---|
| P0 赶工导致 Schema 反复破坏 | 所有 Worker 重写 | 两轮跨角色评审，v1.0 后兼容演进 |
| 文档与代码漂移 | 文档失去可信度 | 生成制品和 CI drift check |
| Prompt/评测后补 | 无法证明质量变化 | Phase 0 建骨架和基线 |
| DDL 只在空库验证 | 生产迁移锁表/失败 | 生产规模快照测试和 expand/contract |
| Worker 契约只写成功路径 | 重试和取消混乱 | 强制错误、超时、幂等、迟到结果章节 |
| 沙箱兼容性未测 | 测试无法运行或隔离降级 | 按语言维护兼容矩阵，不静默回退 |
| Golden 集只含缺陷 PR | 系统靠大量误报换 recall | 无缺陷 PR 作为发布门禁 |
| 事件版本和实现版本混淆 | 回放失败 | 分离五类版本维度 |
| 过早引入复杂基础设施 | 延迟 MVP | 先定义可替换契约，再升级运行时 |
| 责任人不明确 | 文档长期 draft | 每份文档 owner、reviewer、截止时间 |

---

## 28. 里程碑看板模板

| ID | Owner | Reviewer | 状态 | 计划完成 | 机器制品 | 阻塞项 | Gate |
|---|---|---|---|---|---|---|---|
| D01 | Backend Lead | Worker/API Owners | Draft | W2 | JSON Schema | 枚举未冻结 | P0 |
| D02 | Data Lead | Security/SRE | Planned | W2 | Alembic/DDL | D01 | P0 |
| D03 | Platform Lead | API/Worker Owners | Planned | W2 | Compatibility CI | D01 | P0 |
| D04 | Worker Owners | Platform Lead | Planned | W4 | Contract tests | D01/D03 | P1 |
| D05 | Platform | Security | Planned | W5 | Images/profiles | D04 | P1 |
| D06 | LLM Lead | Evaluation | Skeleton | W5 | Prompt manifest | D01/D04 | P1 |
| D07 | API Owner | IDE/Backend | Planned | W5 | OpenAPI/clients | D01/D03 | P1 |
| D08 | Evaluation | Tech Lead | Skeleton | W7 | Dataset/runner | D01/D06 | P2 |

实际项目应在 Issue Tracker 中维护此表，文档只保留最新快照或链接。

---

## 29. 立即执行清单

### 第 1 天

- 指定 D01、D02、D03、D06、D08 owner。
- 创建文档和制品目录。
- 冻结 ID、时间、哈希、ArtifactRef、ErrorDetail 的公共约定。
- 建立 Schema 生成和 Golden 校验 CI。

### 第 2～3 天

- 完成公共 Envelope、Issue、PatchCandidate、VerificationResult 初稿。
- 建立 Issue 和 Task 状态转换矩阵。
- 选取第一批 20～50 个评测样本。
- 创建第一版 Prompt manifest，即使模板尚未稳定。

### 第 4～5 天

- 用 Golden 示例驱动跨对象引用约束。
- 根据访问模式设计 DDL 和索引。
- 定义事件兼容规则和 N-1/N 测试。
- 运行第一份基线评测并归档版本信息。

### 第 2 周

- 完成 P0 联合评审。
- 从空库迁移、执行 RLS 测试和事件回放。
- 发布 Contracts v1.0 候选版。
- 只有 P0 Gate 通过后，才启动六类 Worker 的并行实现。

---

## 30. 最终验收原则

v2.1 文档体系的成功，不以“16 份 Markdown 均已创建”为标准，而以以下结果为准：

1. 开发者可以只依据契约文档独立实现生产方和消费方，并通过契约测试。
2. 数据库可以从空库和前一版本安全迁移，租户隔离有负面测试。
3. 滚动升级期间 N-1/N Worker 可以共同运行，事件可持续回放。
4. 每次模型调用都能还原 Prompt、模型、输入制品和策略版本。
5. 每次发布都能在固定回归集上得到带置信区间的质量、成本和时延对比。
6. 沙箱配置、网络策略和资源限制可以在干净环境复现。
7. 生产故障有告警、runbook、回滚和演练记录。
8. 记忆冲突和失效不会静默污染后续审查。

最终工程链路应达到：

```text
设计决策可追溯
→ 契约可生成
→ 示例可校验
→ 实现可替换
→ 部署可复现
→ 质量可比较
→ 故障可恢复
→ 变更可演进
```

这才是 CodeReview-MAS 从 v2.0“可实施设计稿”迈向真正工程实现的完成标志。
