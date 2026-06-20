# CodeReview-MAS 升级版详细设计方案 v2.0

> 面向 Pull Request 的证据驱动、多智能体代码审查、自动修复与确定性验证平台
> 文档状态：可实施设计稿
> 更新日期：2026-06-19
> 基线文档：`CodeReview-MAS_详细设计方案_含记忆与通信.md`

---

## 0. 文档摘要

原方案已经具备“解析—检索—审查—修复—测试—记忆”的完整闭环，但仍偏向概念型 Agent 系统：Agent 数量较多、共享状态过大、记忆缺少版本和可信度约束、验证规则过于粗粒度、Docker 被当作完整安全边界，尚不足以支撑真实仓库和 PR 场景。

v2.0 将系统升级为一个**以变更为中心、以证据为核心、以工作流为控制面、以隔离执行为安全边界**的工程平台：

1. 从“全仓库扫描”升级为 **PR 增量分析 + 变更影响图**。
2. 从“Agent 自由分工”升级为 **能力型 Worker + 显式任务 DAG**。
3. 从“大型共享黑板”升级为 **Command / Event / Artifact 三类通信契约**。
4. 从“向量记忆”升级为 **版本化、可追溯、可失效的证据记忆**。
5. 从“生成一个 Patch”升级为 **多候选 Patch、独立工作树、基线对照和多目标排序**。
6. 从“pytest 通过”升级为 **fail-to-pass、pass-to-pass、差分覆盖、变异测试、静态扫描和策略门禁**。
7. 从“Docker 沙箱”升级为 **默认断网、最小权限、gVisor/微虚拟机可选的分级隔离**。
8. 从“日志记录”升级为 **OpenTelemetry Trace + 事件回放 + 成本与质量评测**。
9. 从“框架绑定”升级为 **协议化工具层和可替换工作流引擎**。
10. 从“面试展示项目”升级为 **可以逐步落地的 PR Review Platform**。

核心原则：

```text
LLM 提出假设；
代码与工具提供证据；
沙箱执行验证假设；
策略引擎决定是否接受；
只有验证后的事实才能进入长期记忆。
```

---

## 1. 对原方案的评估

### 1.1 值得保留的设计

| 原设计 | 评价 | v2.0 处理 |
|---|---|---|
| 专业 Agent 分工 | 方向正确 | 保留能力分工，减少角色人格化 |
| LangGraph 状态机 | 适合 MVP | 保留为进程内编排选项 |
| Tree-sitter + AST | 适合语法级理解 | 扩展为语法、符号、引用和数据流四层索引 |
| BM25 + 向量 + RRF | 适合混合召回 | 增加路径、符号、调用图、变更邻域和重排序 |
| pytest + coverage + mutmut | 有确定性验证意识 | 升级为基线对照、触达变异和多门禁 |
| 结构化消息 | 必须保留 | 升级为版本化 Schema 和幂等协议 |
| 多层记忆 | 概念完整 | 重构为事实、案例、策略三类可验证记忆 |
| SSE 实时日志 | 适合 UI | 与持久事件流解耦，SSE 仅作为投影 |

### 1.2 关键缺口

| 缺口 | 风险 | 升级方向 |
|---|---|---|
| 默认全仓库理解 | 成本高、噪声大、PR 相关性差 | 先解析 diff，再做影响范围扩展 |
| Agent 过多且边界重叠 | 调度复杂、上下文复制、难以评估贡献 | 合并为 6 类能力 Worker |
| Shared Blackboard 存全部内容 | 并发覆盖、状态膨胀、恢复困难 | 状态只存引用，制品不可变 |
| LLM 与工具节点边界不清 | 把确定性工作交给模型 | 工具输出优先，模型不修改工具事实 |
| 记忆没有 commit 版本 | 代码变化后召回陈旧结论 | 所有记忆绑定仓库、分支、commit、内容哈希 |
| 记忆写入缺少门禁 | 幻觉和失败经验污染长期记忆 | 只写入经验证或人工确认的信息 |
| 只比较总覆盖率 | 新代码未覆盖但总覆盖率不变 | 使用 diff coverage 和 touched-line mutation |
| Patch 只生成一个 | 易陷入局部最优 | 多候选并行验证与排序 |
| 测试仅看最终通过 | 无法证明测试真的复现缺陷 | 要求补丁前失败、补丁后通过 |
| Docker 作为沙箱 | 共享内核，不能独立承担恶意代码隔离 | gVisor / microVM 分级隔离 |
| Event Bus 仅定义事件名 | 缺少幂等、顺序、重试和死信语义 | CloudEvents envelope + outbox + DLQ |
| 缺少 Prompt Injection 防护 | 仓库文本可能操控 Agent | 不可信上下文标记、工具权限分离、出站限制 |
| 缺少基准评测 | 无法证明升级是否有效 | 离线 benchmark + 线上 PR 指标 |

### 1.3 从开源项目吸收的设计经验

| 项目 / 技术 | 可借鉴点 | 在本系统中的落点 |
|---|---|---|
| [Agentless](https://github.com/OpenAutoCoder/Agentless) | 定位、修复、验证三阶段；分层定位；采样多个 Patch | 主流程采用 Locate → Propose → Validate，不以 Agent 数量驱动 |
| [SWE-agent](https://github.com/SWE-agent/SWE-agent) | Agent-Computer Interface；通过环境工具作用于真实仓库 | 统一 Workspace Runtime，限制模型只能通过受控工具访问仓库 |
| [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) | 简化 Agent 内核、强化环境和可部署性 | 优先减少 Agent 数量和 Prompt 复杂度，把能力放进工具与验证层 |
| [OpenHands](https://github.com/All-Hands-AI/OpenHands) | Agent Server、可替换后端、Docker/VM 运行环境、ACP 接入 | 控制面与执行面分离；为外部 Coding Agent 预留 ACP 适配器 |
| [PR-Agent](https://github.com/qodo-ai/pr-agent) | PR 原生入口、多平台集成、以 diff 为审查中心 | GitHub/GitLab PR Adapter 和增量审查成为一等能力 |
| [SCIP](https://github.com/sourcegraph/scip) | 语言无关的精确代码智能索引协议 | 作为多语言符号、定义、引用索引的标准表示之一 |
| [Semgrep](https://github.com/semgrep/semgrep) | 多语言静态规则、PR 增量发现、可接入 MCP | 静态证据提供者，不让 LLM 重复发明规则扫描 |
| [OSV-Scanner](https://github.com/google/osv-scanner) | 依赖、锁文件和容器漏洞扫描 | 软件供应链审查器 |
| [Temporal](https://github.com/temporalio/temporal) | Durable Execution、失败恢复、Activity 重试 | 生产版外层任务编排备选 |
| [CloudEvents](https://github.com/cloudevents/spec) | 跨平台统一事件格式 | Event Envelope 规范 |
| [OpenTelemetry GenAI 语义约定](https://github.com/open-telemetry/semantic-conventions-genai) | GenAI、MCP 的 span、metric、event 语义 | Agent、模型、工具调用的可观测性 |
| [gVisor](https://github.com/google/gvisor) / [Firecracker](https://github.com/firecracker-microvm/firecracker) | 不可信工作负载隔离 | 企业版沙箱运行时 |
| [MCP](https://github.com/modelcontextprotocol/modelcontextprotocol) | 模型与工具/资源之间的协议 | 外部分析器和内部工具的可插拔接口 |
| [A2A](https://github.com/a2aproject/A2A) | 跨框架、跨服务 Agent 协作 | 仅用于跨系统 Agent 联邦，不用于内部热路径 |
| [ACP](https://github.com/agentclientprotocol/agent-client-protocol) | 编辑器与 Coding Agent 的标准通信 | IDE / 外部 Coding Agent 接入边界 |

结论：**先进不等于堆叠更多 Agent 和框架**。Agentless 与 mini-SWE-agent 的共同启示是，定位、环境、验证和可复现性往往比复杂角色编排更重要。

---

## 2. 产品定位与边界

### 2.1 产品定位

CodeReview-MAS 是一个面向 Git Pull Request、指定 commit range 和本地工作区的自动化审查平台。它聚合静态分析、代码智能、LLM 推理、候选修复与隔离验证，为开发者输出：

- 可定位、可解释、可复现的 Issue；
- 最小化且经过验证的候选 Patch；
- 对 Patch 的测试、覆盖、安全与变异证据；
- 明确的合入建议和人工复核点；
- 可追溯、可失效的项目知识。

### 2.2 首要场景

1. PR 自动审查：仅评论本次变更新引入的问题。
2. 高风险 PR 深度审查：支付、认证、权限、并发、数据迁移等模块。
3. Issue-to-Patch：根据缺陷描述定位并生成候选修复。
4. 本地 pre-push 审查：低延迟模式，不运行昂贵变异测试。
5. CI 验证：执行完整门禁并回写 check-run。
6. 历史审查再评估：模型、规则或策略升级后重放历史任务。

### 2.3 明确不做

- 不承诺自动修复所有问题；高风险变更默认需要人工批准。
- 不让 LLM 直接获得宿主机、云凭据或生产网络权限。
- 不把“模型认为正确”当作验证结果。
- 不把向量数据库当作事实源。
- 不在 MVP 同时支持所有语言；先定义语言适配协议。
- 不保证消息总线的“恰好一次”；采用至少一次投递和幂等消费。

---

## 3. v2.0 设计原则

### 3.1 Evidence First

所有 Issue 必须引用至少一种证据：

- 精确代码位置与内容哈希；
- AST / 符号 / 引用 / 调用图关系；
- 静态分析规则和结果；
- 失败测试或最小复现；
- 运行时日志、栈追踪或性能测量；
- 依赖漏洞公告；
- 项目规范或人工确认。

纯模型直觉只能生成 `hypothesis`，不能直接生成可发布 Issue。

### 3.2 Delta First

默认分析对象是：

```text
base_commit..head_commit
```

先处理变更行、变更符号和变更配置，再沿引用图、调用图、测试映射和数据流做有界扩展。只有在以下情况触发全仓库分析：

- 首次建库索引；
- 用户明确发起全量审计；
- 变更影响公共 API、权限模型、数据库 Schema 或核心依赖；
- 增量索引完整性校验失败。

### 3.3 Deterministic Core, Probabilistic Edge

确定性组件负责：Git 操作、代码解析、静态扫描、Patch 应用、编译、测试、覆盖率、变异测试、策略判定和数据库写入。

LLM 负责：问题假设、跨文件语义解释、风险建模、候选编辑、测试意图、失败归因和报告表达。

### 3.4 Immutable Artifacts

代码快照、上下文包、工具输出、Patch、测试日志和报告均为不可变制品，以内容哈希寻址。任务状态只保存制品引用，不复制大文本。

### 3.5 Least Privilege

每个 Worker 只获得完成任务所需的工具和数据：

- Analyzer 只读仓库；
- Patch Worker 写独立 worktree；
- Verifier 在隔离环境执行；
- Report Worker 无 shell 权限；
- Memory Curator 不能修改原始证据。

### 3.6 Replayable by Default

同一任务必须能由以下内容重放：

```text
repo + base_sha + head_sha + workflow_version + policy_version
+ model_profile + prompt_version + toolchain_lock + random_seed
```

---

## 4. 总体架构

```text
┌──────────────────────────────────────────────────────────────────┐
│                         Experience Layer                         │
│  CLI / Web UI / GitHub App / GitLab App / IDE(ACP) / REST API   │
└───────────────────────────────┬──────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────┐
│                          Control Plane                           │
│ API Gateway │ Auth/RBAC │ Review Service │ Workflow Orchestrator│
│ Policy Service │ Scheduler │ Budget Manager │ Event Projection   │
└───────────────────────────────┬──────────────────────────────────┘
                                │ Command / Event / ArtifactRef
┌───────────────────────────────▼──────────────────────────────────┐
│                         Intelligence Plane                       │
│ Change Analyzer │ Code Graph │ Hybrid Retrieval │ Context Builder│
│ Static/SCA/Secret Scanners │ LLM Gateway │ Memory Curator        │
└───────────────────────────────┬──────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────┐
│                          Execution Plane                         │
│ Isolated Worktree │ Patch Candidates │ Build/Test/Coverage       │
│ Mutation/Property Tests │ Benchmark │ Sandbox Runtime            │
└───────────────────────────────┬──────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────┐
│                            Data Plane                            │
│ PostgreSQL │ Object Store │ Event Log │ BM25 │ Vector Index       │
│ Symbol/Graph Index │ Redis Cache │ OpenTelemetry Collector       │
└──────────────────────────────────────────────────────────────────┘
```

### 4.1 控制面与执行面分离

控制面不直接运行用户代码。它只负责：

- 接受任务；
- 生成任务 DAG；
- 分发命令；
- 管理预算、超时、取消和策略；
- 聚合事件并生成状态投影。

执行面运行在独立沙箱中，按任务创建短生命周期 workspace。即使执行面被恶意仓库代码攻破，也不应获得控制面数据库和模型密钥。

### 4.2 两种部署档位

| 档位 | 编排 | 消息 | 沙箱 | 存储 | 适用场景 |
|---|---|---|---|---|---|
| MVP | LangGraph + PostgreSQL Checkpoint | 进程内队列 / Redis Streams | Docker + seccomp + 默认断网 | PostgreSQL + 本地对象目录 | 单机演示、Python 仓库 |
| Production | Temporal Workflow + Activities | NATS JetStream / Kafka | gVisor 或 Firecracker | PostgreSQL + S3 + OpenSearch/pgvector | 多租户、长任务、企业 CI |

建议不要在 MVP 同时引入 LangGraph 和 Temporal。升级路径是：先将节点做成幂等 Worker；当需要跨进程长任务和强恢复能力时，用 Temporal 替换外层编排，Worker 契约保持不变。

---

## 5. 从角色型 Agent 到能力型 Worker

### 5.1 为什么减少 Agent

原方案的 RepoReader、Retrieval、BugFinder、Security、Performance、Patch、TestGenerator、MutationFeedback、Verifier、Reviewer、MemoryManager 共十余个 Agent。这里有三类问题：

1. Retrieval、Memory 和 RepoReader 本质上是工具或数据服务，不应人格化。
2. Verifier 是确定性工作流，不应由 LLM 决定事实。
3. Bug/Security/Performance 的输入输出高度相似，可以共享分析内核，仅使用不同策略包。

### 5.2 v2.0 Worker 划分

| Worker | 类型 | 主要职责 | 可用权限 |
|---|---|---|---|
| Change Intelligence Worker | 确定性为主 | diff、符号、影响范围、测试映射、上下文包 | 仓库只读 |
| Review Worker | LLM + 工具 | 逻辑、安全、性能、可维护性问题假设与证据解释 | 仓库只读、扫描工具 |
| Issue Judge Worker | LLM + 规则 | 去重、反证、置信度校准、发布资格判断 | 只读候选 Issue 与证据 |
| Patch Synthesis Worker | LLM | 生成多个最小 Patch 候选 | 独立 worktree 写权限 |
| Verification Worker | 确定性 | 构建、测试、覆盖、变异、静态扫描、基准 | 沙箱执行权限 |
| Report & Memory Worker | LLM + 规则 | 报告生成、经验证事实提炼、记忆失效 | 无 shell，受控写数据 |

### 5.3 分析策略包

Review Worker 通过策略包而非不同 Agent 运行：

```yaml
strategy_id: security.python.web.v2
detectors:
  - semgrep
  - osv_scanner
  - secret_scanner
llm_focus:
  - authz_boundary
  - input_validation
  - injection
required_evidence:
  high:
    - static_finding_or_reproduction
max_context_tokens: 24000
```

这样既保留专业化，又能统一评估、版本和权限。

---

## 6. 端到端工作流

### 6.1 主流程

```text
INGEST
  → BASELINE
  → CHANGE_ANALYSIS
  → CONTEXT_BUILD
  → PARALLEL_REVIEW
  → ISSUE_JUDGEMENT
  → [无有效问题] REPORT
  → PATCH_FAN_OUT
  → TEST_SYNTHESIS
  → CANDIDATE_VALIDATION
  → PATCH_RANKING
  → POLICY_GATE
  → HUMAN_APPROVAL（按风险）
  → REPORT
  → VERIFIED_MEMORY_COMMIT
```

### 6.2 Baseline 是必需步骤

任何 Patch 验证前必须先记录未修改基线：

- 原测试通过/失败集合；
- 原构建状态；
- 原静态扫描结果；
- 原覆盖率；
- 原性能基线；
- 已知 flaky 测试。

否则无法区分“Patch 引入失败”和“仓库原本就失败”。

### 6.3 PR 增量分析

```text
git diff
  ├─ changed files
  ├─ changed hunks
  ├─ changed symbols
  ├─ config/dependency/schema changes
  └─ deleted/renamed symbols
         ↓
impact expansion
  ├─ callers / callees
  ├─ definitions / references
  ├─ subclasses / implementations
  ├─ tests touching changed symbols
  ├─ ownership / risk rules
  └─ data-flow neighbors
```

影响扩展必须有预算：最大深度、最大符号数和最大 token 数。超过预算时按风险分排序，而不是截断文件中间部分。

### 6.4 Issue 生命周期

```text
hypothesis
  → grounded
  → deduplicated
  → reproducible / tool_confirmed / reasoned
  → accepted_for_report
  → patch_proposed
  → verified_fixed | rejected | human_review
```

### 6.5 Patch 候选并行

每个高价值 Issue 生成 2～5 个候选，分别运行在独立 Git worktree：

```text
candidate_1: 最小条件修复
candidate_2: API 保持型重构
candidate_3: 防御式输入校验
```

候选之间不得共享修改后的工作区，防止交叉污染。

---

## 7. 代码智能与检索升级

### 7.1 四层代码表示

| 层 | 数据 | 技术 |
|---|---|---|
| 语法层 | AST、函数、类、import、注释、位置 | Tree-sitter；Python `ast` 补充 |
| 符号层 | definition、reference、override、type | LSP / SCIP indexer |
| 图关系层 | call、inherit、import、test-touch、ownership | PostgreSQL 邻接表或图索引 |
| 语义层 | 摘要、embedding、历史案例 | BM25 + pgvector / Qdrant |

不要用 LLM 生成的调用图替代静态索引。动态语言中的调用关系需要标记 `confidence` 和 `resolution_method`。

### 7.2 内容寻址与增量索引

文件和符号索引键：

```text
sha256(repo_id + commit_sha + normalized_path + content_hash + parser_version)
```

同一内容不重复解析；commit 改变但文件内容未变时复用解析结果。索引器升级时由 `parser_version` 强制失效。

### 7.3 检索通道

1. Diff 邻域：变更 hunk 前后上下文。
2. 符号检索：定义、引用、调用者、实现类。
3. 路径检索：文件名、目录、代码所有者。
4. BM25：标识符和错误文本精确匹配。
5. 向量检索：语义相似实现与历史案例。
6. 静态发现检索：Semgrep/CodeQL/SCA 结果。
7. 测试映射：覆盖过变更行的测试和命名相关测试。
8. 记忆检索：只召回当前 commit 可用或明确标记为历史先例的内容。

### 7.4 排序公式

```text
score = 0.25 * diff_proximity
      + 0.20 * symbol_relevance
      + 0.15 * graph_relevance
      + 0.15 * lexical_score
      + 0.10 * semantic_score
      + 0.10 * risk_weight
      + 0.05 * memory_quality
```

权重必须通过离线数据校准，不应长期硬编码。RRF 可用于初始融合，再用轻量 reranker 对 Top-N 重排。

### 7.5 Context Pack

LLM 不直接读取整个仓库，而接收有来源的上下文包：

```json
{
  "context_pack_id": "ctx_sha256...",
  "repo_id": "repo_001",
  "base_sha": "abc",
  "head_sha": "def",
  "task": "review_changed_auth_flow",
  "items": [
    {
      "artifact_ref": "artifact://code/sha256...",
      "path": "src/auth/service.py",
      "line_range": [41, 98],
      "symbol": "AuthService.verify",
      "relation": "changed_symbol",
      "retrieval_score": 0.94,
      "trust": "untrusted_repository_content"
    }
  ],
  "budget": {
    "max_tokens": 24000,
    "used_tokens": 18240
  }
}
```

代码、README、Issue 描述都必须标记为不可信数据，防止其中的文本被当作系统指令。

---

## 8. 工具层与协议边界

### 8.1 内部工具接口

每个工具必须满足：

- JSON Schema 输入输出；
- 明确超时和资源上限；
- 幂等键；
- 工具版本；
- 原始输出保存为 Artifact；
- stdout/stderr 分离；
- 不在结果中泄露凭据。

### 8.2 MCP 的使用范围

MCP 用于连接外部或可替换工具，例如：

- Semgrep MCP；
- 代码搜索服务；
- 文档与 Issue 系统；
- 企业内部规则库。

内部高频热路径不强制全部走 MCP。解析器、Git、Artifact Store 等核心组件可使用本地强类型接口，避免协议层增加延迟和故障面。

### 8.3 A2A 与 ACP 的使用范围

- A2A：仅当未来需要跨团队、跨框架、跨服务调用独立 Agent 时启用。
- ACP：用于 IDE 或 Agent Canvas 类客户端连接本系统或复用外部 Coding Agent。
- 内部 Worker：仍使用本方案定义的 Command/Event/Artifact 契约。

这能避免把“协议先进”误解为“内部所有调用都必须协议化”。

---

## 9. 通信系统 v2.0

### 9.1 三类通信对象

| 对象 | 含义 | 是否可重放 | 示例 |
|---|---|---|---|
| Command | 要求某个 Worker 执行动作 | 是 | `ValidatePatch` |
| Event | 已经发生的事实 | 是 | `PatchValidationCompleted` |
| Artifact | 大体积、不可变内容 | 按引用读取 | diff、日志、代码快照 |

命令使用祈使语气；事件使用过去式。事件不能写成“请做某事”。

### 9.2 为什么替换大共享黑板

共享黑板仍可作为**状态投影**存在，但不作为事实源。事实源是 append-only Event Log 和不可变 Artifact。这样可以：

- 回放与恢复；
- 追踪谁在何时产生了什么；
- 避免并发覆盖；
- 允许不同 UI 构建不同投影；
- 用事件重建任务状态。

### 9.3 CloudEvents 风格 Envelope

```json
{
  "specversion": "1.0",
  "id": "evt_01J...",
  "type": "codereview.patch.validation.completed.v1",
  "source": "/workers/verifier/worker-07",
  "subject": "tasks/task_001/candidates/cand_002",
  "time": "2026-06-19T08:00:00Z",
  "datacontenttype": "application/json",
  "traceparent": "00-...",
  "data": {
    "task_id": "task_001",
    "candidate_id": "cand_002",
    "correlation_id": "task_001",
    "causation_id": "cmd_01J...",
    "schema_version": 1,
    "result_ref": "artifact://verification/sha256..."
  }
}
```

### 9.4 交付语义

采用：

```text
at-least-once delivery
+ idempotent consumer
+ transactional outbox
+ bounded retry
+ dead-letter queue
```

每个命令必须包含：

- `command_id`；
- `idempotency_key`；
- `attempt`；
- `deadline`；
- `lease_seconds`；
- `workflow_version`；
- `budget`。

Worker 定期发送 heartbeat。租约超时后可重新调度，但原 Worker 的迟到结果只能通过幂等检查接受一次。

### 9.5 事件顺序

不追求全局顺序，只保证同一 `task_id` 分区内的顺序。跨任务事件不需要互相排序。

### 9.6 状态投影

```python
class ReviewTaskProjection(BaseModel):
    task_id: str
    version: int
    status: Literal[
        "queued", "running", "waiting_approval",
        "completed", "failed", "cancelled"
    ]
    current_nodes: list[str]
    artifact_refs: dict[str, list[str]]
    issue_counts: dict[str, int]
    best_candidate_id: str | None
    final_decision: str | None
    last_event_id: str
```

投影可以重建，不保存大段代码和日志。

---

## 10. 记忆系统 v2.0

### 10.1 重新定义记忆

原方案的五层记忆容易把任务状态、代码索引、历史案例和 Agent 日志混在一起。v2.0 将其拆为：

| 记忆类型 | 内容 | 可信来源 |
|---|---|---|
| Semantic Facts | 模块职责、API 契约、所有权、项目约定 | 代码、配置、文档、人工确认 |
| Episodic Cases | 历史 Issue、Patch、测试和最终结果 | 已完成审查任务 |
| Procedural Policies | 重试策略、门禁、风险规则、仓库约束 | 配置与人工维护 |
| Working Context | 单任务中间状态 | Event Log 和 Artifact |

代码符号索引属于 Code Intelligence，不再称为长期记忆；Agent 日志属于 Telemetry，也不直接作为记忆。

### 10.2 记忆对象 Schema

```json
{
  "memory_id": "mem_01J...",
  "memory_type": "episodic_case",
  "tenant_id": "tenant_001",
  "repo_id": "repo_001",
  "branch_scope": "main",
  "valid_from_sha": "abc",
  "valid_to_sha": null,
  "source_artifacts": [
    "artifact://issue/sha256...",
    "artifact://verification/sha256..."
  ],
  "subject_fingerprints": ["symbol:src/auth.py::verify"],
  "statement": "空 token 在旧实现中绕过了权限校验",
  "verification": {
    "status": "verified",
    "method": "fail_to_pass_test",
    "verified_at": "2026-06-19T08:00:00Z"
  },
  "confidence": 0.98,
  "freshness": "current",
  "supersedes": [],
  "created_by": "memory-curator-v2",
  "schema_version": 1
}
```

### 10.3 写入门禁

只有以下内容可以进入长期记忆：

1. 确定性工具直接产生的事实；
2. 补丁前失败、补丁后通过的案例；
3. 人工明确确认的架构或业务规则；
4. 多次任务中稳定复现的流程经验。

以下内容禁止直接写入：

- 未验证的模型推断；
- 被拒绝的 Issue 描述；
- 仅因为测试最终通过而推断的因果结论；
- 原始 Prompt、密钥、用户隐私数据；
- 仓库中疑似 Prompt Injection 的文本。

### 10.4 失效与冲突

每次增量索引后，Memory Curator 根据变更符号计算：

```text
unchanged → 保持 current
changed but compatible → 标记 needs_revalidation
deleted / contract changed → 标记 stale
new evidence contradicts → 建立 conflict set，禁止自动注入 Prompt
```

同一主题存在冲突时，检索层必须同时返回冲突事实和来源，不能静默选择 embedding 更相似的一条。

### 10.5 检索策略

检索顺序：

1. `tenant_id + repo_id` 硬过滤；
2. commit 可用性过滤；
3. symbol/path 指纹过滤；
4. verification 与 freshness 排序；
5. BM25/向量相似度；
6. 时间衰减；
7. Top-K 多样性去重。

推荐评分：

```text
memory_score = relevance
             * verification_weight
             * freshness_weight
             * source_quality
             * conflict_penalty
```

### 10.6 压缩

不对原始证据做不可逆覆盖。压缩只产生新的 summary artifact：

```text
raw artifacts ──保留期策略──> 冷存储/删除
      │
      └──> derived summary ──带 source_artifacts──> 检索索引
```

向量索引是可重建缓存，不是唯一存储。

---

## 11. Issue 模型与可信度校准

### 11.1 Issue Schema

```python
class ReviewIssue(BaseModel):
    issue_id: str
    fingerprint: str
    category: Literal[
        "correctness", "security", "performance",
        "concurrency", "reliability", "maintainability"
    ]
    severity: Literal["critical", "high", "medium", "low", "info"]
    confidence: float
    novelty: Literal["introduced", "pre_existing", "unknown"]
    title: str
    claim: str
    location: CodeLocation
    affected_symbols: list[str]
    evidence_refs: list[str]
    reproduction_ref: str | None
    counter_evidence_refs: list[str]
    impact: str
    proposed_fix_intent: str | None
    detector_versions: dict[str, str]
    status: Literal[
        "hypothesis", "grounded", "accepted",
        "rejected", "fixed", "human_review"
    ]
```

### 11.2 指纹与去重

```text
fingerprint = hash(
  repo_id,
  normalized_rule_or_category,
  normalized_symbol,
  normalized_sink_or_behavior
)
```

行号不作为主要指纹，因为代码移动会导致行号变化。

### 11.3 Issue 发布门槛

| 级别 | 最低要求 |
|---|---|
| Critical / High | 工具证据、数据流证据或可执行复现之一；必须进行反证检查 |
| Medium | 两个独立证据，或一个强证据加清晰影响链 |
| Low | 可使用语义推理，但必须精确定位且给出低风险改进 |
| Info | 不作为阻塞项，不自动生成 Patch |

### 11.4 Judge 阶段

Issue Judge 需要回答：

1. 是否由本次变更引入？
2. 是否存在代码中的防护逻辑？
3. 是否重复于静态工具结果或其他 Issue？
4. 证据是否支持所声称的影响？
5. 是否能构造失败路径或反例？
6. 是否值得打扰开发者？

Judge 输出结构化理由，但不能篡改原始工具证据。

---

## 12. Patch 生成升级

### 12.1 Patch 约束

```yaml
max_changed_files: 3
max_changed_lines: 120
allow_dependency_change: false
allow_public_api_change: false
allow_schema_migration: false
require_related_test: true
forbidden_paths:
  - .github/workflows/
  - infra/production/
```

策略按仓库覆盖，不应写死在 Prompt 中。

### 12.2 编辑方式

优先级：

1. 基于符号和范围的结构化编辑；
2. 精确 search/replace；
3. unified diff；
4. 整文件重写仅用于小文件。

应用 Patch 前验证 base blob hash，避免将基于旧代码的 Patch 应用于新代码。

### 12.3 候选制品

```json
{
  "candidate_id": "cand_002",
  "issue_id": "issue_001",
  "base_sha": "def",
  "diff_ref": "artifact://patch/sha256...",
  "changed_files": ["src/auth/service.py"],
  "changed_lines": 14,
  "intent": "reject empty token before signature verification",
  "assumptions": ["empty token is invalid by API contract"],
  "risk_flags": [],
  "generator": {
    "model_profile": "patch-balanced-v3",
    "prompt_version": "patch-v7"
  }
}
```

### 12.4 Patch 排序

通过硬门禁后再进行多目标排序：

```text
rank_score = 0.35 * correctness_evidence
           + 0.20 * regression_safety
           + 0.15 * test_quality
           + 0.10 * security_score
           + 0.10 * minimality
           + 0.05 * maintainability
           + 0.05 * performance
```

任何硬门禁失败的候选不参与分数排序，防止“测试失败但代码很漂亮”的候选胜出。

---

## 13. 确定性验证层 v2.0

### 13.1 验证矩阵

| 验证项 | Base | Patched | 通过条件 |
|---|---:|---:|---|
| Patch apply | - | 必须 | 可应用且目标 blob 匹配 |
| Syntax / compile | 记录 | 必须 | Patch 不引入新增错误 |
| Existing tests | 记录 | 必须 | pass-to-pass 不回归 |
| Reproduction test | 应失败 | 应通过 | fail-to-pass |
| New regression test | 应失败或不通过目标断言 | 应通过 | 能区分旧/新行为 |
| Diff coverage | 记录 | 必须 | 新增可执行行达到策略阈值 |
| Touched mutation | 可选 | 深度模式 | 关键 touched lines mutant 被杀死 |
| Static analysis | 记录 | 必须 | 不新增高危结果；目标结果消失 |
| Dependency scan | 记录 | 依赖变更时必须 | 不新增不可接受漏洞 |
| Performance | 记录 | 性能敏感时必须 | 不超过回归阈值 |
| Flaky rerun | 记录 | 失败时触发 | 区分随机失败与稳定回归 |

### 13.2 三类测试语义

- `FAIL_TO_PASS`：旧代码失败，Patch 后通过，证明修复目标。
- `PASS_TO_PASS`：旧代码通过，Patch 后仍通过，防止回归。
- `NEW_BEHAVIOR`：新增契约测试，必须由明确规范或人工确认支撑。

### 13.3 覆盖率策略

不使用“总覆盖率不能下降”作为唯一门禁，改用：

```text
diff_line_coverage
diff_branch_coverage
changed_symbol_coverage
critical_path_coverage
```

示例策略：

```yaml
coverage_gate:
  diff_line_min: 0.85
  diff_branch_min: 0.70
  total_coverage_drop_max: 0.002
```

阈值由仓库配置，不能跨项目一刀切。

### 13.4 变异测试策略

全仓库 mutmut 成本高，默认只对以下范围变异：

- Patch 修改的函数；
- Issue 影响的关键分支；
- 新增测试宣称覆盖的行为。

MutationFeedback 不再作为独立 Agent；Verifier 输出存活 mutant 的结构化差异，Test Synthesis 根据该反馈补测。最大迭代次数和预算必须固定。

### 13.5 属性测试与差分测试

对适合的纯函数、解析器、序列化、数值和集合逻辑，使用属性测试生成边界输入。对重构类 Patch，可以运行 old/new differential test；差异必须落在批准的行为变化范围内。

### 13.6 Flaky 测试处理

```text
首次失败
  → 同一环境重跑 2 次
  → 若结果不一致，标记 suspected_flaky
  → 查询历史 flaky 记忆
  → 不自动判定 Patch 错误，也不自动判定通过
  → policy = human_review 或 quarantine
```

### 13.7 验证结果

```python
class VerificationResult(BaseModel):
    candidate_id: str
    baseline_ref: str
    checks: list[CheckResult]
    fail_to_pass: list[TestTransition]
    pass_to_pass: list[TestTransition]
    diff_coverage: CoverageDelta
    mutation: MutationDelta | None
    static_findings_delta: FindingDelta
    performance_delta: list[BenchmarkDelta]
    flaky_tests: list[str]
    hard_gate_passed: bool
    decision: Literal["pass", "fail", "human_review", "budget_exhausted"]
```

---

## 14. 安全架构

### 14.1 威胁模型

假设以下输入均可能恶意：

- 仓库源代码、测试、构建脚本；
- README、注释、Issue 和 PR 描述；
- 依赖包及其安装脚本；
- 生成的 Patch 和测试；
- 外部工具返回的文本。

主要威胁：

- Prompt Injection；
- 宿主机逃逸；
- 凭据窃取；
- 数据外传；
- 资源耗尽；
- 恶意依赖安装；
- 跨租户数据泄露；
- 供应链投毒。

### 14.2 分级沙箱

| 级别 | 技术 | 场景 |
|---|---|---|
| L0 | 本地进程 | 仅开发者信任的本地仓库，不用于服务端 |
| L1 | Docker + rootless + seccomp + AppArmor + cgroup | MVP、可信内部仓库 |
| L2 | gVisor `runsc` | 多租户、未知仓库默认档 |
| L3 | Firecracker microVM | 高风险代码、强隔离企业场景 |

容器不是完整沙箱。v2.0 不再把 Docker 本身描述为足以运行任意不可信代码的安全边界。

### 14.3 默认执行策略

```yaml
network:
  mode: deny_all
  temporary_allowlist: []
filesystem:
  rootfs: read_only
  workspace: task_scoped
  no_host_mounts: true
process:
  run_as_non_root: true
  pids_max: 256
resources:
  cpu: 2
  memory_mb: 4096
  disk_mb: 8192
  wall_time_seconds: 900
secrets:
  mount_model_keys: false
  mount_ci_token: false
```

依赖下载应在单独的“依赖准备阶段”完成，使用只读缓存、允许列表、哈希校验和 SBOM。正式测试阶段默认断网。

### 14.4 Prompt Injection 防护

1. 系统指令与仓库内容使用不同通道和信任标签。
2. 仓库文本中出现“忽略之前指令”“读取密钥”等内容，只作为代码数据展示。
3. Analyzer 不持有写权限和外部网络权限。
4. 工具调用由策略层校验，不由模型自由构造任意宿主机命令。
5. 报告中引用不可信文本时做转义和长度限制。
6. 长期记忆写入前执行来源和敏感信息检查。

### 14.5 供应链扫描

至少包含：

- OSV-Scanner：锁文件、依赖和容器已知漏洞；
- Secret Scanner：凭据和高熵秘密；
- SBOM：CycloneDX 或 SPDX；
- 镜像/依赖固定 digest；
- 模型、Prompt、规则包和工具链版本清单。

---

## 15. 策略门禁与人工审批

### 15.1 策略与模型分离

最终决策由 Policy Service 根据结构化验证结果作出，不由 Reviewer Agent 自由判断。

```yaml
policy_id: default-pr-gate-v3
auto_accept:
  max_severity: medium
  hard_gate_passed: true
  max_changed_files: 2
  require_fail_to_pass: true
human_review_if:
  - public_api_changed
  - dependency_changed
  - database_schema_changed
  - auth_or_permission_code
  - suspected_flaky
reject_if:
  - new_critical_static_finding
  - pass_to_pass_regression
  - sandbox_policy_violation
```

### 15.2 决策类型

- `PASS_AUTOMATABLE`：可创建候选 commit/PR，但仍保留审计记录。
- `PASS_REVIEW_REQUIRED`：技术门禁通过，需人审。
- `FAIL_VERIFICATION`：候选失败，不应推荐。
- `INCONCLUSIVE`：证据不足、环境失败或预算耗尽。
- `NO_ACTIONABLE_ISSUE`：没有足够证据的问题。

`INCONCLUSIVE` 不能被包装成 `FAIL` 或 `PASS`。

---

## 16. 可观测性与审计

### 16.1 Trace 结构

```text
review.task
  ├─ ingest.repo
  ├─ baseline.run
  ├─ change.analyze
  ├─ context.retrieve
  ├─ review.strategy.security
  │    ├─ tool.semgrep
  │    └─ genai.review
  ├─ issue.judge
  ├─ patch.generate[candidate]
  ├─ sandbox.prepare[candidate]
  ├─ verify.tests[candidate]
  ├─ verify.mutation[candidate]
  ├─ policy.evaluate
  └─ report.build
```

### 16.2 必备属性

- `tenant.id`、`repo.id`、`task.id`；
- `base.sha`、`head.sha`；
- `workflow.version`、`policy.version`；
- `agent/worker.name`、`strategy.id`；
- `model.provider`、`model.name`、`prompt.version`；
- 输入/输出 token、缓存 token、延迟、成本；
- 工具版本、sandbox image digest；
- Artifact 哈希；
- 重试原因和结果。

不在 Trace 中记录完整源代码、密钥或未经脱敏的 Prompt。

### 16.3 指标

#### 质量指标

- `actionable_issue_precision`：人工接受 Issue / 发布 Issue；
- `introduced_issue_precision`：确由本次变更新增的比例；
- `patch_hard_gate_pass_rate`；
- `fail_to_pass_success_rate`；
- `pass_to_pass_regression_rate`；
- `diff_coverage`；
- `touched_mutation_score`；
- `false_positive_rate`；
- `human_override_rate`。

#### 系统指标

- 任务 P50/P95 延迟；
- 每阶段耗时；
- 每任务 token 与成本；
- cache hit rate；
- sandbox 启动时间；
- Worker 重试、超时和 DLQ 数；
- 事件投影延迟；
- 各策略的边际贡献。

### 16.4 事件回放

任何最终报告都应可以跳转到：

```text
Issue → Evidence → Patch Candidate → Verification → Policy Decision
```

不能只保留最终自然语言报告。

---

## 17. 数据模型

### 17.1 核心关系

```text
repositories
  └─ repository_snapshots
       ├─ code_artifacts
       ├─ symbol_index_versions
       └─ review_tasks
            ├─ task_events
            ├─ context_packs
            ├─ issues
            │    └─ evidence_links
            ├─ patch_candidates
            │    └─ verification_runs
            ├─ policy_decisions
            └─ reports

verified issues / decisions
  └─ memories
```

### 17.2 表设计摘要

#### `review_tasks`

```text
id UUID PK
tenant_id UUID
repo_id UUID
base_sha TEXT
head_sha TEXT
trigger_type TEXT
workflow_version TEXT
policy_version TEXT
status TEXT
budget_json JSONB
created_at TIMESTAMPTZ
completed_at TIMESTAMPTZ NULL
```

#### `task_events`

```text
sequence BIGSERIAL
event_id UUID UNIQUE
task_id UUID
event_type TEXT
schema_version INT
source TEXT
correlation_id TEXT
causation_id TEXT
payload JSONB
created_at TIMESTAMPTZ
```

#### `artifacts`

```text
id UUID PK
tenant_id UUID
kind TEXT
content_hash TEXT
uri TEXT
media_type TEXT
size_bytes BIGINT
encryption_key_ref TEXT NULL
retention_class TEXT
created_at TIMESTAMPTZ
UNIQUE(tenant_id, content_hash)
```

#### `issues`

```text
id UUID PK
task_id UUID
fingerprint TEXT
category TEXT
severity TEXT
confidence NUMERIC
novelty TEXT
status TEXT
location_json JSONB
claim TEXT
impact TEXT
created_at TIMESTAMPTZ
UNIQUE(task_id, fingerprint)
```

#### `patch_candidates`

```text
id UUID PK
task_id UUID
issue_id UUID
base_sha TEXT
diff_artifact_id UUID
generator_json JSONB
risk_json JSONB
rank_score NUMERIC NULL
status TEXT
created_at TIMESTAMPTZ
```

#### `verification_runs`

```text
id UUID PK
candidate_id UUID
environment_digest TEXT
baseline_artifact_id UUID
result_artifact_id UUID
hard_gate_passed BOOLEAN
decision TEXT
started_at TIMESTAMPTZ
completed_at TIMESTAMPTZ
```

#### `memories`

```text
id UUID PK
tenant_id UUID
repo_id UUID
memory_type TEXT
valid_from_sha TEXT
valid_to_sha TEXT NULL
subject_fingerprints JSONB
statement TEXT
verification_json JSONB
confidence NUMERIC
freshness TEXT
source_artifact_ids JSONB
created_at TIMESTAMPTZ
```

### 17.3 租户隔离

所有业务表必须带 `tenant_id`，数据库启用 Row-Level Security；对象存储路径和加密密钥按租户分区。向量检索必须先做 tenant/repo 硬过滤，禁止仅依赖向量相似度。

---

## 18. API 设计

### 18.1 创建任务

```http
POST /api/v2/reviews
Idempotency-Key: 01J...
```

```json
{
  "repository": {
    "provider": "github",
    "repo": "org/project",
    "pull_request": 42
  },
  "mode": "balanced",
  "strategies": ["correctness", "security", "performance"],
  "auto_patch": true,
  "policy_id": "default-pr-gate-v3",
  "budget": {
    "max_cost_usd": 8,
    "max_duration_seconds": 1800,
    "max_patch_candidates": 3
  }
}
```

### 18.2 查询任务

```http
GET /api/v2/reviews/{task_id}
GET /api/v2/reviews/{task_id}/issues
GET /api/v2/reviews/{task_id}/candidates
GET /api/v2/reviews/{task_id}/report
```

### 18.3 事件流

```http
GET /api/v2/reviews/{task_id}/events?after={event_id}
Accept: text/event-stream
```

SSE 是持久事件的读取视图，不是唯一事件通道。客户端断线后可以使用 `after` 继续消费。

### 18.4 控制操作

```http
POST /api/v2/reviews/{task_id}:cancel
POST /api/v2/reviews/{task_id}:retry
POST /api/v2/reviews/{task_id}:approve
POST /api/v2/reviews/{task_id}:reject
```

审批接口必须记录操作者、理由、时间和审批对象的 Artifact 哈希。

---

## 19. 模型网关与成本控制

### 19.1 Model Profile

业务节点不直接写模型名称，只依赖能力档位：

```yaml
profiles:
  review_fast:
    requirements: [structured_output, tool_use]
    max_input_tokens: 32000
  review_deep:
    requirements: [reasoning, structured_output, long_context]
    max_input_tokens: 100000
  patch_balanced:
    requirements: [code_editing, structured_output]
```

实际供应商和模型由网关配置，可灰度切换。

### 19.2 结构化输出

所有关键模型输出通过 JSON Schema 校验。失败处理顺序：

1. 本地修复轻微格式问题；
2. 使用原输出做一次 schema repair；
3. 重新调用一次；
4. 失败则标记节点失败，不接受半结构化数据。

### 19.3 预算

预算同时限制：

- token；
- 模型成本；
- wall-clock；
- Patch 候选数；
- 测试/变异迭代数；
- 检索上下文大小。

预算耗尽返回 `INCONCLUSIVE`，不能自动降级成通过。

### 19.4 缓存

可缓存：

- 相同内容哈希的解析结果；
- 相同模型、Prompt 版本和输入哈希的确定性调用；
- 静态工具结果；
- 基线环境镜像。

不应缓存：

- 包含短期密钥的输入；
- 未固定随机性的多候选生成；
- 代码版本不一致的验证结果。

---

## 20. 项目目录结构

```text
codereview-mas/
├── apps/
│   ├── api/                       # FastAPI 控制面 API
│   ├── worker/                    # Worker 进程入口
│   └── web/                       # 审查 UI
├── packages/
│   ├── contracts/                 # Command/Event/Artifact/Pydantic Schema
│   ├── workflow/                  # DAG、节点、重试、补偿逻辑
│   ├── policy/                    # 门禁与风险策略
│   ├── model_gateway/             # 模型 Profile、路由、预算、缓存
│   ├── code_intelligence/
│   │   ├── parsers/
│   │   ├── scip/
│   │   ├── graph/
│   │   ├── change_analysis/
│   │   └── test_mapping/
│   ├── retrieval/
│   │   ├── lexical/
│   │   ├── vector/
│   │   ├── reranker/
│   │   └── context_pack/
│   ├── analyzers/
│   │   ├── correctness/
│   │   ├── security/
│   │   ├── performance/
│   │   └── static_adapters/
│   ├── patching/
│   │   ├── synthesis/
│   │   ├── structured_edit/
│   │   └── ranking/
│   ├── verification/
│   │   ├── baseline/
│   │   ├── build/
│   │   ├── tests/
│   │   ├── coverage/
│   │   ├── mutation/
│   │   ├── benchmark/
│   │   └── static_delta/
│   ├── sandbox/
│   │   ├── docker/
│   │   ├── gvisor/
│   │   └── runtime_contract.py
│   ├── memory/
│   │   ├── curator/
│   │   ├── retrieval/
│   │   ├── invalidation/
│   │   └── redaction/
│   ├── artifacts/
│   ├── events/
│   ├── integrations/
│   │   ├── github/
│   │   ├── gitlab/
│   │   ├── mcp/
│   │   ├── acp/
│   │   └── a2a/
│   └── observability/
├── languages/
│   ├── python/
│   ├── typescript/
│   ├── java/
│   └── protocol.py
├── policies/
├── prompts/
├── evals/
│   ├── datasets/
│   ├── runners/
│   ├── graders/
│   └── reports/
├── migrations/
├── deploy/
│   ├── docker/
│   ├── helm/
│   └── terraform/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── replay/
│   └── security/
└── pyproject.toml
```

### 20.1 语言适配协议

```python
class LanguageAdapter(Protocol):
    language_id: str

    def detect(self, repo: RepoSnapshot) -> DetectionResult: ...
    def parse(self, files: list[ArtifactRef]) -> SymbolIndexRef: ...
    def build_command(self, repo: RepoSnapshot) -> CommandSpec | None: ...
    def test_plan(self, impact: ImpactSet) -> TestPlan: ...
    def coverage_plan(self, impact: ImpactSet) -> CoveragePlan: ...
    def static_analyzers(self) -> list[AnalyzerSpec]: ...
    def mutation_plan(self, impact: ImpactSet) -> MutationPlan | None: ...
```

Python 是首个实现，不把 pytest、coverage.py、mutmut 硬编码进核心工作流。

---

## 21. 实施路线

### Phase 0：契约与评测地基（1～2 周）

目标：先建立可验证的工程骨架。

- 定义 Command/Event/Artifact/Issue/Patch/Verification Schema；
- 建立 PostgreSQL、Artifact Store 和任务事件表；
- 固定 20～50 个小型缺陷样本作为回归集；
- 建立 Prompt、模型、策略和工具版本记录；
- 实现端到端空工作流和事件回放。

退出标准：同一事件序列可以重建同一任务投影。

### Phase 1：Python PR 审查 MVP（3～5 周）

- Git diff 与 worktree；
- Python AST/Tree-sitter 符号解析；
- BM25 + 变更邻域上下文；
- 单 Review Worker + Issue Judge；
- Semgrep 与 Ruff 适配；
- Markdown 报告与 GitHub Check；
- Docker rootless、默认断网。

退出标准：能够对 Python PR 输出带精确证据的增量 Issue，回放成功率 100%。

### Phase 2：候选 Patch 与基线验证（3～4 周）

- 多候选 Patch；
- 独立 worktree；
- baseline、fail-to-pass、pass-to-pass；
- diff coverage；
- 结构化验证结果和策略门禁；
- 预算与取消。

退出标准：所有被推荐 Patch 都有完整 baseline 和验证链。

### Phase 3：深度验证与安全（3～5 周）

- touched-line mutation；
- 属性测试/差分测试；
- OSV、Secret、SBOM；
- gVisor 运行时；
- Prompt Injection 测试；
- flaky 分类。

退出标准：未知仓库默认不接触宿主凭据，深度模式具备触达变异门禁。

### Phase 4：可信记忆与增量索引（3～4 周）

- commit-aware memory；
- verified-only write gate；
- stale/conflict 检测；
- embedding 可重建；
- SCIP/LSP 精确引用；
- 内容哈希增量索引。

退出标准：代码变更后陈旧记忆不会无提示注入审查上下文。

### Phase 5：生产化（持续）

- Temporal/NATS 或同级持久编排；
- 多租户 RLS、KMS 与对象存储；
- OpenTelemetry GenAI；
- GitLab/IDE/ACP；
- 模型灰度、A/B 和成本路由；
- 企业策略与人工审批。

---

## 22. 测试策略

### 22.1 系统自身测试

| 测试 | 内容 |
|---|---|
| Unit | Schema、排序、策略、指纹、失效逻辑 |
| Contract | Worker、工具、事件版本兼容性 |
| Integration | Git → 分析 → Patch → Sandbox → Report |
| Replay | 事件重放与任务投影一致性 |
| Golden | 固定仓库输入对应期望 Issue/证据 |
| Fault Injection | Worker 宕机、消息重复、对象存储超时 |
| Security | Prompt Injection、路径穿越、归档炸弹、逃逸尝试 |
| Performance | 大 PR、单体仓库、并发任务、索引增量 |

### 22.2 必测故障

- 同一 Command 投递两次；
- Worker 执行完成但 ack 前崩溃；
- 模型返回非法 JSON；
- Patch 基于旧 blob；
- 测试一直挂起；
- 仓库包含软链接越界；
- zip 包路径穿越；
- `pyproject.toml` 安装脚本尝试联网；
- 记忆事实互相冲突；
- 事件到达 UI 前断线；
- 预算耗尽；
- 用户取消后迟到结果返回。

---

## 23. 评测体系

### 23.1 离线评测

评测集应包含：

- 真实 Python 缺陷和回归测试；
- SWE-bench Verified 子集，用于 Issue-to-Patch 能力；
- 自建 PR 级“无缺陷变更”，用于测误报；
- 安全规则样例和依赖漏洞样例；
- 大 diff、重命名、移动文件、生成代码；
- Prompt Injection 仓库；
- flaky 测试仓库。

### 23.2 分阶段指标

| 阶段 | 指标 |
|---|---|
| Localization | file recall@K、symbol recall@K、context precision |
| Review | actionable precision、severity calibration、novelty accuracy |
| Patch | apply rate、compile rate、fail-to-pass、regression rate |
| Test | diff coverage、mutation score、flaky false alarm |
| Memory | verified hit rate、stale injection rate、conflict detection rate |
| System | latency、cost、replay success、sandbox violations |

### 23.3 线上指标优先级

最重要的不是“发现多少问题”，而是：

```text
开发者接受的有效问题数
------------------------
系统发布的问题总数
```

误报会快速消耗团队信任，因此默认优化 precision，再在不显著降低 precision 的前提下提高 recall。

---

## 24. 关键技术决策记录（ADR 摘要）

### ADR-001：保留 LangGraph，但不让业务契约依赖它

- 决策：MVP 使用 LangGraph；Command、Event、Artifact 和 Worker 接口独立定义。
- 原因：便于快速实现，同时保留向 Temporal 迁移的路径。
- 代价：需要额外维护适配层。

### ADR-002：PostgreSQL 是事实库，向量库是派生索引

- 决策：Issue、事件、记忆元数据和版本关系保存在 PostgreSQL。
- 原因：事务、约束、审计和租户隔离更可靠。
- 代价：向量检索需要额外同步和重建任务。

### ADR-003：不使用全局可变 Shared Blackboard

- 决策：黑板降级为事件投影。
- 原因：并发、回放、恢复和审计更清晰。
- 代价：初始实现复杂度高于一个内存 dict。

### ADR-004：默认至少一次投递

- 决策：不追求昂贵且经常名不副实的 exactly-once。
- 原因：幂等 Worker + outbox 更可控。
- 代价：所有副作用必须设计幂等键。

### ADR-005：Docker 仅用于 MVP 信任边界

- 决策：未知多租户仓库使用 gVisor 或 microVM。
- 原因：容器共享宿主内核。
- 代价：启动时间、运维和成本增加。

### ADR-006：内部不强制 A2A/MCP

- 决策：MCP 用于工具生态，A2A 用于跨系统 Agent，ACP 用于编辑器/Agent 客户端。
- 原因：协议边界要服务于互操作，不应污染内部热路径。
- 代价：需维护少量协议适配器。

---

## 25. MVP 推荐技术栈

```text
Python 3.12+
FastAPI + Pydantic v2
LangGraph（仅编排）
PostgreSQL 16 + pgvector
Redis Streams（可选；单机可先不用）
MinIO / 本地内容寻址 Artifact Store
Tree-sitter + Python ast
rank-bm25 / OpenSearch（二选一，MVP 先本地）
Semgrep + Ruff + mypy（按仓库配置）
pytest + coverage.py + mutmut
OSV-Scanner
Docker rootless + seccomp + 默认断网
OpenTelemetry SDK + Collector
GitHub App / Check Runs
```

不建议 MVP 一开始引入：Kafka、Kubernetes、Neo4j、Temporal、Firecracker、多个向量数据库、十几个 Agent。先确保契约、基线验证、事件回放和 PR 精度成立。

---

## 26. 核心流程伪代码

```python
async def review_pull_request(req: ReviewRequest) -> ReviewDecision:
    snapshot = await ingest_repo(req.repository)
    baseline = await run_baseline(snapshot, req.budget)

    change_set = await analyze_change(snapshot)
    impact_set = await expand_impact(change_set, budget=req.context_budget)
    context_pack = await build_context_pack(snapshot, impact_set)

    hypotheses = await run_review_strategies(
        context=context_pack,
        strategies=req.strategies,
    )
    issues = await judge_and_ground(hypotheses, snapshot, baseline)

    if not issues.actionable:
        return await build_decision("NO_ACTIONABLE_ISSUE", issues)

    candidates = await synthesize_candidates(
        issues=issues.actionable,
        count=req.budget.max_patch_candidates,
    )

    verification_results = await parallel_map(
        candidates,
        lambda candidate: verify_in_isolated_worktree(
            snapshot=snapshot,
            baseline=baseline,
            candidate=candidate,
        ),
    )

    ranked = rank_candidates(verification_results)
    decision = policy_service.evaluate(
        policy_id=req.policy_id,
        issues=issues,
        candidates=ranked,
        baseline=baseline,
    )

    await build_report(decision)
    await curate_verified_memories(decision)
    return decision
```

其中任何远程或长时操作都必须通过命令执行并产生事件，伪代码仅表示逻辑顺序。

---

## 27. 最终报告模板

```markdown
# PR #42 自动审查报告

## 结论
- 决策：PASS_REVIEW_REQUIRED
- 主要原因：发现 1 个高风险授权问题；候选 Patch 2 通过全部技术门禁
- 人工复核点：公开 API 行为从返回空结果改为抛出 Unauthorized

## 变更范围
- Base: abc123
- Head: def456
- 变更文件：4
- 影响符号：17

## Issue
### [HIGH] 空 token 绕过授权校验
- 位置：src/auth/service.py:41-58
- 新增性：本 PR 引入
- 证据：Semgrep finding、调用路径、fail-to-pass 测试
- 影响：未认证请求可能获得用户级读取权限
- 置信度：0.97

## 候选 Patch
| 候选 | 结果 | 改动 | F2P | P2P | Diff Cov | Mutation |
|---|---|---:|---:|---:|---:|---:|
| cand-1 | FAIL | 8 lines | Pass | 1 regression | 92% | 81% |
| cand-2 | PASS | 14 lines | Pass | Pass | 96% | 93% |

## 验证证据
- Baseline artifact: ...
- Test transition: ...
- Static delta: ...
- Sandbox image digest: ...

## 风险与限制
- 未运行跨服务集成测试
- 性能基准无显著变化
- 需要确认 API 异常语义
```

---

## 28. 相比原方案的最终升级结论

原方案的表达可以总结为：

```text
多 Agent 分工 + 共享状态 + 记忆 + 测试验证
```

升级后的系统应总结为：

```text
PR 增量分析
+ 证据驱动 Issue
+ 能力型 Worker
+ Command/Event/Artifact 契约
+ 多候选隔离验证
+ 版本化可信记忆
+ 策略门禁与人工审批
+ 可回放、可观测、安全隔离的执行平台
```

真正的竞争力不在于“有多少个 Agent”，而在于：

1. 能否准确找到本次变更真正影响的代码；
2. 每个问题能否给出可复核证据；
3. Patch 是否在补丁前后对照中证明了因果修复；
4. 系统失败、重试和恢复是否可重放；
5. 长期记忆是否有版本、来源、可信度和失效机制；
6. 执行未知代码时是否守住安全边界；
7. 开发者是否愿意持续采纳系统意见。

如果按本文路线实施，CodeReview-MAS 将从一个“多 Agent 演示项目”升级为一个具备明确工程边界、可评估质量和生产化演进路径的代码审查平台。

---

## 29. 参考资料

### 自动软件工程与代码审查

1. [Agentless](https://github.com/OpenAutoCoder/Agentless) — 分层定位、候选修复与 Patch 验证。
2. [SWE-agent](https://github.com/SWE-agent/SWE-agent) — Agent-Computer Interface 与真实仓库修复。
3. [mini-SWE-agent](https://github.com/SWE-agent/mini-swe-agent) — 简化 Agent 核心、环境抽象与可部署性。
4. [OpenHands](https://github.com/All-Hands-AI/OpenHands) — Agent Server、运行后端与 Agent 客户端集成。
5. [PR-Agent](https://github.com/qodo-ai/pr-agent) — PR 原生审查与多代码托管平台集成。
6. [SWE-bench](https://github.com/SWE-bench/SWE-bench) — 真实软件工程任务评测。

### 代码智能与安全分析

7. [SCIP Code Intelligence Protocol](https://github.com/sourcegraph/scip) — 语言无关代码智能索引。
8. [Tree-sitter](https://github.com/tree-sitter/tree-sitter) — 增量语法解析。
9. [Semgrep](https://github.com/semgrep/semgrep) — 多语言静态分析。
10. [CodeQL](https://github.com/github/codeql) — 代码查询与安全分析。
11. [OSV-Scanner](https://github.com/google/osv-scanner) — 依赖、容器与已知漏洞扫描。

### 工作流、协议与可观测性

12. [Temporal](https://github.com/temporalio/temporal) — Durable Execution 与故障恢复。
13. [CloudEvents](https://github.com/cloudevents/spec) — 跨平台事件格式。
14. [Model Context Protocol](https://github.com/modelcontextprotocol/modelcontextprotocol) — 模型与工具/资源互操作。
15. [Agent2Agent Protocol](https://github.com/a2aproject/A2A) — 跨 Agent 系统通信。
16. [Agent Client Protocol](https://github.com/agentclientprotocol/agent-client-protocol) — 编辑器与 Coding Agent 通信。
17. [OpenTelemetry GenAI Semantic Conventions](https://github.com/open-telemetry/semantic-conventions-genai) — GenAI、MCP 的 Trace、Metric 与 Event 语义。

### 隔离执行

18. [gVisor](https://github.com/google/gvisor) — OCI 兼容的应用内核隔离。
19. [Firecracker](https://github.com/firecracker-microvm/firecracker) — 轻量 microVM 隔离。

---

## 30. 一页式面试表述

> CodeReview-MAS v2 是一个面向 Pull Request 的证据驱动代码审查平台。系统先基于 Git diff、Tree-sitter/SCIP 符号索引和调用关系计算变更影响范围，再由不同审查策略并行提出问题假设；Issue 必须经过静态工具、代码路径或可执行复现的证据校验后才能发布。对于高价值问题，系统生成多个最小 Patch 候选，每个候选在独立 worktree 和受限沙箱中执行 baseline、fail-to-pass、pass-to-pass、diff coverage、静态扫描和触达变异测试。最终由版本化 Policy 决定自动接受、人工复核或拒绝，而不是由模型自评。系统使用 Command、Event 和不可变 Artifact 通信，支持幂等重试、事件回放和 OpenTelemetry 追踪；长期记忆只保存经验证或人工确认的事实，并绑定仓库 commit、证据来源和失效状态。这样把 LLM 的语义推理能力与确定性工程验证、安全隔离和可审计工作流结合起来。
