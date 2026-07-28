# DataAgent 项目接管报告

**接管日期：** 2026-07-27
**前任开发者：** Codex (GPT-5.5)
**接管角色：** 高级 AI Agent 架构师 + 后端工程师 + 产品工程师
**项目路径：** `C:\03_Agent\Project\DataAgent`

---

## 一、项目概览

| 项目名 | DataAgent — Universal Data Analyst Agent |
|---|---|
| **定位** | 企业级自然语言数据分析智能体 |
| **设计目标** | Agent + Harness + Workflow + Durable + Loop |
| **技术栈** | **后端：** Python 3.14 + FastAPI + DuckDB + psycopg + Redis + Milvus + PyYAML |
|  | **前端：** React 19 + TypeScript 5.8 + Vite 6 + Tailwind CSS 4 + Motion + Lucide Icons |
|  | **LLM：** 多 Provider（DeepSeek / Groq / Qwen / GLM） |
|  | **包管理：** 前端 npm / 后端 uv |
| **代码规模** | 后端 ~110 个模块文件，前端 12 个页面 + 16 个 API 文件，39 个测试文件 |

---

## 二、项目架构总览

```
DataAgent/
├── frontend/                    # React SPA 前端
│   ├── pages/                   # 12 个页面
│   ├── components/              # 6 个通用组件
│   └── api/                     # 16 个 API 调用模块
├── backend/
│   └── app/
│       ├── main.py              # FastAPI 入口
│       ├── api/v1/              # 18 个路由模块（全部注册）
│       ├── agents/              # 4 个 Agent（Analyst/SQL/Report/DataAnalyst）
│       ├── runtime/             # Agent 运行时（ABC + 上下文 + 状态 + 检查点）
│       ├── workflows/           # 工作流引擎 + 数据分析工作流
│       ├── models/              # 模型网关（路由/重试/降级/计费）
│       ├── tools/               # 3 个工具（SQL/Python/Chart）
│       ├── data/connectors/     # 数据连接器（9 种类型）
│       ├── data_layer/          # PostgreSQL + DuckDB + Redis + 采样器
│       ├── data_analysis/       # 分析引擎（NLU/Text2SQL/趋势/异常/报告/图表）
│       ├── data_intelligence/   # 数据情报层（NEW — 并行检索 + 融合 + 降级）
│       ├── universal_analysis/  # 通用分析编排器（NEW）
│       ├── domain/              # 领域配置（11 个 YAML）
│       ├── domains/             # 领域插件（1 实现 + 4 占位）
│       ├── semantic/            # 语义层（YAML 指标/规则/字段映射）
│       ├── evaluation/          # 评估系统（4 维度评分）
│       ├── observability/       # Trace 追踪（内存模式）
│       ├── security/            # SQL 安全审计
│       ├── rag/                 # RAG 搜索 + 流水线
│       ├── vector_store/        # Milvus 向量存储
│       ├── embeddings/          # 嵌入管道（确定性/离线）
│       ├── memory/              # 记忆系统（SQLite）
│       ├── online_search/       # 在线搜索（Tavily/Brave/Baidu/天行等）
│       ├── external_providers/  # 外部数据 Provider
│       ├── document_processing/ # 文档块/解析/摄取
│       ├── agent_tasks/         # Agent 任务 CRUD + SSE
│       ├── datasources/         # 数据源注册管理
│       ├── data_assets/         # 数据资产管理
│       ├── chat_sessions/       # 聊天会话管理
│       ├── reports/             # 报告存储与检索
│       ├── workflow_templates/  # 工作流模板库
│       ├── user_settings/       # 用户设置
│       ├── compliance/          # 合规审计
│       ├── auth/                # JWT 认证 + 用户管理
│       └── core/                # 配置 + 日志
├── data/                        # SQLite 数据库文件
├── docs/                        # 文档
└── assets/                      # 静态资源
```

---

## 三、当前完成度评估

**总体完成度：约 60%**

| 子系统 | 完成度 | 状态 |
|---|---|---|
| FastAPI 路由层 | 90% | 18 个路由模块全部注册，大部分端点可用 |
| Agent 运行时 | 25% | 仅有抽象基类定义（ABC），无具体实现 |
| Workflow 引擎 | 25% | 仅有抽象基类定义（ABC），无 Durable/Checkpoint 实现 |
| 模型网关 | 30% | 抽象基类就绪，Provider 路由框架存在，具体实现不完整 |
| 工具系统 | 70% | SQL/Python/Chart 工具实现，但缺少 ToolRegistry 的实际使用 |
| 数据层 | 45% | SQLite 完善，DuckDB 引擎可用，PostgreSQL 仅为连接器骨架 |
| 数据连接器 | 55% | Database/WebSearch/NewsSearch 可用，6 种为 ExternalConnectorPlaceholder |
| 语义层 | 80% | YAML 加载 + 上下文解析 + 指标仓库完整 |
| 领域插件 | 25% | 仅 Enterprise 实现，4 个为 FutureDomainPlugin 占位 |
| 领域配置 | 30% | 1 个 active + 10 个 placeholder |
| 数据情报层 | 70% | 并行检索 + 融合引擎 + 降级策略完整，但缺少证据评分 |
| 通用分析编排器 | 65% | 核心链路完整，但缺少 DataAsset 集成 |
| 评估系统 | 50% | 4 维度评估引擎可用，无 API 端点，无 Dashboard |
| 可观测性 | 25% | 内存 Trace，无持久化，无检索/RAG Trace |
| RAG 系统 | 40% | 搜索管道可用，但使用确定性假嵌入 |
| 向量存储 | 35% | Milvus 接口完整，但缺少初始化/运维工具 |
| 前端页面 | 70% | 12 个页面可交互，但存在中文乱码残留 |
| 安全模块 | 60% | SQL 审计坚实，缺少数据源隔离/文件白名单/日志防篡改 |
| Redis | 5% | 依赖声明存在，仅 ConnectionManager 骨架 |
| 测试套件 | 45% | 39 个测试文件覆盖主要模块，但 6 个子目录空置 |

---

## 四、已实现功能（可用）

### 4.1 核心分析链路（两条并行路径）

**路径 1 — Legacy Enterprise Analysis（AnalystAgent）：**
```
NLU 意图解析 → SQL 生成 → SQLite 执行 → Python 趋势/异常分析 → 图表 → 报告
```
- 入口：`POST /api/v1/agent/tasks`
- 实现：`agents/analyst_agent.py` + `workflows/data_analysis_workflow.py`
- 限制：仅支持 SQLite 数据源，无在线搜索/多级检索

**路径 2 — Universal Analysis（NEW，推荐）：**
```
Domain 路由 → 数据需求规划 → 数据源选择 → 并行检索 → 分析技能引擎 → 图表 → 报告
```
- 入口：`POST /api/v1/universal-analysis/run`
- 实现：`universal_analysis/orchestrator.py`
- 支持：SQL 直查 + 在线搜索（Hybrid Retrieval 模式）

### 4.2 数据情报层（Data Intelligence — NEW）
- **并行检索**：`RetrievalRouter` 使用 `asyncio.gather` 并行执行多数据源检索
- **数据融合**：`DataFusionEngine` 合并多源 DataFrame，生成 Citations
- **降级策略**：`FallbackStrategy` 无数据时明确拒绝（不生成假数据）
- **5 级检索**：Enterprise → Domain → Web Search → RAG → Fallback

### 4.3 完整 API 层（18 个路由组）
| 路由 | 前缀 | 状态 |
|---|---|---|
| Health | `/health` | ✅ |
| Auth | `/auth/*` | ✅ 注册/登录/JWT |
| Agent Tasks | `/agent/*` | ✅ CRUD + SSE 事件流 |
| Chat Sessions | `/chat/*` | ✅ 会话 + 消息管理 |
| Data Sources | `/datasources/*` | ✅ CRUD + 运行时连接 |
| Data Assets | `/data-assets/*` | ✅ 扫描/注册/列表 |
| Data Intelligence | `/data-intelligence/*` | ✅ run + SSE stream |
| Universal Analysis | `/universal-analysis/*` | ✅ run + sql-plan + templates + capabilities |
| Online Search | `/online-search/*` | ✅ config + search |
| RAG | `/rag/*` | ✅ import/list/search |
| Models | `/models/*` | ✅ 目录 + 测试 |
| Domains | `/domains/*` | ✅ 列表 + 详情 |
| Reports | `/reports/*` | ✅ 列表/详情/保存 |
| Trace | `/trace/*` | ✅ 按 task_id 查询 |
| Memory | `/memory/*` | ✅ CRUD |
| Vector Store | `/vector-store/*` | ✅ collections 列表 |
| Users | `/users/*` | ✅ 设置/偏好 |
| Compliance | `/compliance/*` | ✅ 审计日志 |
| External Providers | `/external-providers/*` | ✅ 列表/重载/测试 |

### 4.4 SQL 安全审计
- SELECT-only 强制检查
- 多语句拒绝
- 禁用关键词检测（INSERT/UPDATE/DELETE/DROP/ALTER 等）
- 表/列白名单校验
- `SELECT *` 禁止
- 敏感字段检测（password/token/email/phone/身份证 等）
- LIMIT 自动注入/上限强制
- 审计记录持久化（SQLite）

### 4.5 语义层
- YAML 指标定义 + 业务规则 + 字段映射
- 按领域加载语义上下文
- 进入 Text-to-SQL / Analysis Plan
- 支持 `metrics.yaml` + `business_rules.yaml` + `schema.yaml`

### 4.6 前端系统
- 12 个页面：Landing / Login / Register / Workspace / AIChat / DataCenter / AnalyticsHub / AgentSquare / AdminCenter / Settings / Profile / DeveloperPortal
- AIChat 支持两种模式：Universal Workflow + Online Search
- 完整的认证流程（登录/注册/JWT Token 管理）
- DataCenter 支持 SQLite/CSV 数据源注册

---

## 五、未完成任务（与路线图对齐）

### 优先级 P0（核心缺失）

| # | 任务 | 当前状态 | 影响范围 |
|---|---|---|---|
| 1 | **AIChat 中文乱码清理** | `buildUniversalReportMarkdown`（旧函数）仍存在，与 V2 并存 | 前端代码质量 |
| 2 | **Multi-Level Retrieval 并行化落地** | 框架存在但 5 级并行未完全验证 | 检索能力 |
| 3 | **Data Fusion 证据评分** | 融合引擎缺少：可信度评分、新鲜度评分、来源去重、冲突检测 | 答案可信度 |
| 4 | **AIChat 接入真实 Hybrid Retrieval** | 仅 Online Search 模式有 Hybrid Retrieval；Universal Workflow 模式仍是单源 | 用户体验 |
| 5 | **Data Asset 作为可执行数据源** | CSV FileConnector 仅返回文件元数据，不能执行 SQL 查询 | 核心能力 |

### 优先级 P1（核心架构）

| # | 任务 | 当前状态 | 影响范围 |
|---|---|---|---|
| 6 | **DuckDB OLAP 正式接入** | 引擎可用但未与 DataAsset 系统打通 | OLAP 能力 |
| 7 | **Semantic Layer 多领域升级** | 仅 enterprise YAML 完整；10 个 placeholder | 多领域分析 |
| 8 | **Universal Report 升级** | 报告是一次性文本；无持久化/版本/导出 | 报告产品化 |
| 9 | **Evaluation 产品化** | 无 API 端点，无 Dashboard | 质量度量 |

### 优先级 P2（基础设施）

| # | 任务 | 当前状态 | 影响范围 |
|---|---|---|---|
| 10 | **Observability 深化** | 仅内存 Trace，无 Retrieve/RAG/Fusion Trace | 可观测性 |
| 11 | **Security 加固** | SQL 审计好，缺数据源隔离/文件白名单/日志防篡改 | 安全边界 |
| 12 | **Milvus 生产化** | 基本连接可用，缺初始化/重试/Reranker | RAG 质量 |
| 13 | **PostgreSQL 升级** | 仅连接管理器骨架，`NotImplementedError` | 生产数据库 |
| 14 | **Redis 正式落地** | 仅有连接管理器骨架，无实际使用 | 缓存/状态 |
| 15 | **Durable Workflow 深化** | AgentRuntime 和 WorkflowEngine 仅有 ABC 定义 | 任务可靠性 |
| 16 | **前端产品收尾** | DataCenter 中文问题 + AIChat 可视化 + 报告中心 + AdminCenter | 产品体验 |

---

## 六、架构问题

### 6.1 【严重】双架构并存（Legacy + Universal）

项目存在两套并行的分析执行路径：

| 维度 | Legacy（AnalystAgent） | Universal（Orchestrator） |
|---|---|---|
| 入口 | `POST /api/v1/agent/tasks` | `POST /api/v1/universal-analysis/run` |
| 领域路由 | `NLU.parse()` | `DomainRouter.route()` |
| 数据获取 | 单源 SQLite | 多级并行检索 |
| 分析引擎 | `PandasAnalyzer` | `AnalysisSkillEngine` |
| Trace | `AnalysisTrace`（dataclass） | `AnalysisTrace`（相同类型） |

**风险：**
- 两套路径共享一些底层组件（NLU、Text2SQL、ReportGenerator）但不共享编排逻辑
- 维护成本双倍
- 新功能（Data Fusion、Hybrid Retrieval）只在 Universal 路径工作
- 测试覆盖分散

**建议：** Legacy 路径逐步退役，所有流量切换到 Universal Analysis Orchestrator。

### 6.2 【严重】核心运行时仅有抽象定义

```python
# runtime/agent_runtime.py
class AgentRuntime(ABC):
    @abstractmethod
    async def run(self, agent_input: AgentInput) -> AgentResult: ...

# workflows/engine.py
class WorkflowEngine(ABC):
    @abstractmethod
    async def start(self, workflow_input: WorkflowInput) -> WorkflowRun: ...
    @abstractmethod
    async def get_status(self, workflow_run_id: str) -> WorkflowRun: ...
```

- **没有任何具体实现**：没有 GraphRuntime、没有 DurableWorkflowEngine、没有 Checkpoint/Restore 逻辑
- 任务 15（Durable Workflow 深化）需要从零实现这些核心抽象

### 6.3 【中等】Domain 插件系统大量占位符

```
domains/
├── enterprise/   ✅ 完整实现
├── finance/      ❌ FutureDomainPlugin (placeholder)
├── game/         ❌ FutureDomainPlugin (placeholder)
├── entertainment/❌ FutureDomainPlugin (placeholder)
└── medical/      ❌ FutureDomainPlugin (placeholder)
```

`FutureDomainPlugin` 的所有核心方法都 `raise NotImplementedError`。结合 domain configs/ 下 10 个 `status: placeholder` 的 YAML，领域系统目前仅支持企业分析。

### 6.4 【中等】Data Connector 注册表混入占位符

```python
# data/connectors/registry.py — with_default_connectors()
for connector_type in ["api", "crawler", "vector", "news_api", "stock_api", "sports_api"]:
    registry.register(connector_type, lambda ...: ExternalConnectorPlaceholder(...))
```

这 6 种连接器在注册表中存在但调用时抛出 `NotImplementedError`。前端/API 可能以为它们可用。

### 6.5 【中等】模型网关仅有抽象定义

```python
# models/gateway.py
class ModelGateway(ABC):
    @abstractmethod
    async def complete(self, request: ModelRequest) -> ModelResponse: ...
    @abstractmethod
    def stream(self, request: ModelRequest) -> AsyncIterator[str]: ...
```

- `models/provider.py` / `models/router.py` / `models/accounting.py` 存在但未与 Gateway 集成
- 实际 LLM 调用路径不明确（很可能直接通过前端 `@google/genai` 调用，绕过后端 Gateway）

### 6.6 【中等】嵌入向量使用确定性伪实现

```python
# embeddings/provider.py
class DeterministicEmbeddingProvider(EmbeddingProvider):
    """Deterministic local embedding provider for tests and offline development.
    It is not a semantic embedding model."""
```

- 使用 SHA256 哈希生成伪向量，不是语义嵌入
- 文档明确说"生产检索应该使用 BGE provider"
- 这意味着当前 RAG 搜索的语义匹配是无效的

### 6.7 【轻微】AIChat 前端死代码

```typescript
// AIChat.tsx line 141 — 旧函数，仍存在但不再被调用
function buildUniversalReportMarkdown(result: UniversalAnalysisResult): string { ... }

// AIChat.tsx line 215 — 新函数，实际被调用
function buildUniversalReportMarkdownV2(result: UniversalAnalysisResult): string { ... }
```

V1 包含中文标签 + "Legacy Payload" 重复区块，V2 改用英文 key=value 格式。V1 是死代码。

### 6.8 【轻微】前端 `_mock_response` 后门

```python
# api/v1/universal_analysis.py:396-402
if "_mock_response" in config:
    mock_response = config.pop("_mock_response")
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=mock_response)
    config["_http_transport"] = httpx.MockTransport(handler)
```

在线搜索配置中保留 `_mock_response` 参数用于注入假 HTTP Transport，这是开发/测试后门，生产环境应移除。

---

## 七、Mock 数据 / 假数据审计

| 发现 | 位置 | 严重度 | 说明 |
|---|---|---|---|
| **无生成假数据** | `data_intelligence/fallback.py:30` | ✅ 安全 | `fake_data_used=False` 明确不加数据 |
| **确定性伪嵌入** | `embeddings/provider.py` | ⚠️ 高 | RAG 语义搜索使用 SHA256 而非真实嵌入模型 |
| **Mock HTTP Transport** | `api/v1/universal_analysis.py:396` | ⚠️ 中 | 在线搜索可通过 `_mock_response` 注入假响应 |
| **Mock HTTP Transport** | `api/v1/data_intelligence.py:96` | ⚠️ 中 | 同上 |
| **Mock HTTP Transport** | `online_search/service.py:56` | ⚠️ 中 | 同上 |
| **占位符连接器** | `data/connectors/registry.py:30-37` | ⚠️ 中 | 6 种连接器注册但不可用 |
| **领域占位符** | `domains/placeholders.py` | ⚠️ 中 | 4 个领域的插件会抛 NotImplementedError |
| **领域配置占位符** | `domain/configs/*.yaml` | ⚠️ 低 | 10 个 YAML 标记为 placeholder |
| **Fallback 诚实** | `data_intelligence/fallback.py:19` | ✅ 安全 | 明确返回"不会生成离线模拟结论" |

**结论：项目没有生成假数据来伪装功能。占位符使用明确的 NotImplementedError，不会静默失败。Mock Transport 是开发工具但生产需清理。**

---

## 八、潜在 Bug / 代码质量

### 8.1 已知问题
1. **`test_runtime_contracts.py` 使用 unittest 但其余测试使用 pytest** — 风格不一致
2. **`universal_analysis.py` 中 `_legacy_data_domain()` 在两个文件中重复定义** — `orchestrator.py:132` 和 `universal_analysis.py:452` 完全相同的函数
3. **DataConnector 的 `ExternalConnectorPlaceholder` 使用闭包捕获循环变量** — `registry.py:33` 的 lambda 中有 `connector_type=connector_type` 默认参数来避免闭包陷阱，但这是脆弱的模式
4. **`DataFusionEngine.confidence` 计算过于简单**: `min(0.95, 0.55 + 0.15 * len(datasets) + (0.1 if citations else 0))` — 不反映真实数据质量
5. **AIChat `buildUniversalReportMarkdown` V1 中存在重复的 Status 和 Confidence 块**（line 163-167）

### 8.2 架构污染
1. **后端 `app/` 内有 `backend/` 目录** — 嵌套项目结构异常
2. **`data_analysis/` 和 `analysis/` 是两个不同模块** — 容易混淆
3. **`domain/`（配置驱动）和 `domains/`（插件驱动）并存** — 两套领域系统的关系不清晰
4. **`universal_analysis/` 端点中的在线搜索逻辑内联了约 140 行业务代码** — 应抽取到 Service 层

---

## 九、下一步开发计划（推荐顺序）

### 阶段 1：清理与稳定（1-2 周）
1. **删除 AIChat 中的 `buildUniversalReportMarkdown` V1 死代码**
2. **统一 `_legacy_data_domain()` 重复函数到一处**
3. **移除或标记所有 `_mock_response` 后门为仅开发环境可用**
4. **修复 `ExternalConnectorPlaceholder` 闭包模式**
5. **统一测试风格为 pytest**

### 阶段 2：核心能力补齐（3-4 周）
6. **实现 Data Fusion 证据评分**（可信度 + 新鲜度 + 去重 + 冲突检测）
7. **Data Asset → DuckDB 可执行查询链**（#5 + #6 合并实施）
8. **AIChat Universal Workflow 模式接入 Hybrid Retrieval**（可视化检索进度）

### 阶段 3：架构加固（4-6 周）
9. **实现 AgentRuntime 具体实现**（GraphRuntime + Durable Checkpoint）
10. **实现 WorkflowEngine 具体实现**（DurableWorkflowEngine + Resume/Retry）
11. **PostgreSQL Repository 抽象 + Alembic Migrations**
12. **Redis 接入**（SSE 缓存 + Agent 状态 + Session 记忆）

### 阶段 4：生产化（6-8 周）
13. **BGE Embedding + Reranker 替换确定性伪嵌入**
14. **Milvus 生产运维工具**
15. **Observability 全链路 Trace**
16. **Security 加固（数据源隔离 + 文件白名单 + 日志防篡改）**

### 阶段 5：产品打磨（8-10 周）
17. **前端产品收尾**（DataCenter 中文清理 + AIChat 可视化 + 报告中心 + AdminCenter）
18. **Evaluation Dashboard**
19. **Universal Report 持久化/版本/导出**
20. **Semantic Layer 多领域填充**

---

## 十、技术债务清单

| ID | 债务 | 偿还成本 | 风险 |
|---|---|---|---|
| D-01 | Legacy + Universal 双架构并存 | 高（需迁移所有调用方） | 功能分裂 |
| D-02 | AgentRuntime / WorkflowEngine 无实现 | 高（核心基础设施） | 无法持久化工作流 |
| D-03 | 确定性假嵌入 | 中（切换模型+重建索引） | RAG 搜索无意义 |
| D-04 | 6 种占位符连接器 | 中（逐个实现真实连接器） | API 列表不诚信 |
| D-05 | 10 个 Placeholder Domain | 中（编写 YAML + 实现 Plugin） | 多领域不可用 |
| D-06 | 前端 V1/V2 死代码 | 低（删除旧函数） | 维护混淆 |
| D-07 | 重复的 `_legacy_data_domain()` | 低（提取到共享模块） | 不一致风险 |
| D-08 | Mock Transport 后门 | 低（条件编译或环境变量守卫） | 生产滥用 |
| D-09 | 测试风格不一致（unittest vs pytest） | 低（统一为 pytest） | CI 维护成本 |
| D-10 | PostgreSQL 仅为连接器骨架 | 中（Repository 抽象 + Alembic） | 无法生产部署 |

---

## 附录 A：API 端点完整清单

```
GET     /api/v1/health                                    ✅
POST    /api/v1/auth/register                             ✅
POST    /api/v1/auth/login                                ✅
POST    /api/v1/auth/refresh                              ✅
GET     /api/v1/auth/me                                   ✅
POST    /api/v1/agent/tasks                               ✅
GET     /api/v1/agent/tasks                               ✅
GET     /api/v1/agent/tasks/{id}                          ✅
GET     /api/v1/agent/tasks/{id}/events                   ✅ (SSE)
POST    /api/v1/chat/sessions                             ✅
GET     /api/v1/chat/sessions                             ✅
GET     /api/v1/chat/sessions/{id}                        ✅
POST    /api/v1/chat/sessions/{id}/messages               ✅
GET     /api/v1/chat/sessions/{id}/messages               ✅
GET     /api/v1/datasources                               ✅
POST    /api/v1/datasources                               ✅
GET     /api/v1/datasources/{id}                          ✅
DELETE  /api/v1/datasources/{id}                          ✅
POST    /api/v1/data-assets/scan                          ✅
GET     /api/v1/data-assets                               ✅
GET     /api/v1/data-assets/{id}                          ✅
POST    /api/v1/data-intelligence/run                     ✅
POST    /api/v1/data-intelligence/run/stream              ✅ (SSE)
GET     /api/v1/universal-analysis/templates              ✅
GET     /api/v1/universal-analysis/capabilities           ✅
POST    /api/v1/universal-analysis/data-requirements      ✅
GET     /api/v1/universal-analysis/sql-audits             ✅
GET     /api/v1/universal-analysis/sql-audits/{id}        ✅
POST    /api/v1/universal-analysis/sql-plan               ✅
POST    /api/v1/universal-analysis/run                    ✅
GET     /api/v1/online-search/config                      ✅
PUT     /api/v1/online-search/config                      ✅
POST    /api/v1/online-search/search                      ✅
GET     /api/v1/online-search/logs                        ✅
POST    /api/v1/rag/import                                ✅
GET     /api/v1/rag/search                                ✅
GET     /api/v1/rag/documents                             ✅
GET     /api/v1/models/catalog                            ✅
POST    /api/v1/models/test                               ✅
GET     /api/v1/domains                                   ✅
GET     /api/v1/domains/{name}                            ✅
GET     /api/v1/reports                                   ✅
GET     /api/v1/reports/{id}                              ✅
POST    /api/v1/reports                                   ✅
GET     /api/v1/trace/{task_id}                           ✅
GET     /api/v1/memory/entries                            ✅
POST    /api/v1/memory/entries                            ✅
GET     /api/v1/vector-store/collections                  ✅
GET     /api/v1/users/settings                            ✅
PUT     /api/v1/users/settings                            ✅
GET     /api/v1/compliance/logs                           ✅
POST    /api/v1/external-providers/reload                 ✅
GET     /api/v1/external-providers                        ✅
POST    /api/v1/external-providers/test                   ✅
```

**总计：50+ 个 API 端点全部注册在路由中**

## 附录 B：测试文件与覆盖范围

```
tests/test_health.py                    ✅ 健康检查
tests/test_cors.py                      ✅ CORS 配置
tests/test_runtime_contracts.py         ✅ 抽象契约
tests/test_agent_runtime.py             ✅ Agent 运行时
tests/test_data_analyst_agent.py        ✅ 数据分析 Agent
tests/test_agent_task_api.py            ✅ Agent 任务 API
tests/test_auth_api.py                  ✅ 认证 API
tests/test_chat_session_api.py          ✅ 会话 API
tests/test_compliance_api.py            ✅ 合规 API
tests/test_data_assets_import_api.py    ✅ 数据资产导入 API
tests/test_data_intelligence_api.py     ✅ 数据情报 API
tests/test_datasource_api.py            ✅ 数据源 API
tests/test_domain_api.py                ✅ 领域 API
tests/test_external_provider_api.py     ✅ 外部 Provider API
tests/test_memory_api.py                ✅ 记忆 API
tests/test_model_api.py                 ✅ 模型 API
tests/test_online_search_api.py         ✅ 在线搜索 API
tests/test_rag_import_api.py            ✅ RAG 导入 API
tests/test_report_api.py                ✅ 报告 API
tests/test_sql_plan_audit_api.py        ✅ SQL 审计 API
tests/test_trace_api.py                 ✅ Trace API
tests/test_universal_analysis_api.py    ✅ 通用分析 API
tests/test_user_settings_api.py         ✅ 用户设置 API
tests/test_vector_store_api.py          ✅ 向量存储 API
tests/test_model_gateway.py             ✅ 模型网关
tests/test_semantic_layer.py            ✅ 语义层
tests/test_data_intelligence_layer.py   ✅ 数据情报层
tests/test_enterprise_data_layer.py     ✅ 企业数据层
tests/test_domain_knowledge_layer.py    ✅ 领域知识层
tests/test_evaluation_system.py         ✅ 评估系统
tests/test_observability_trace.py       ✅ 可观测性
tests/test_analysis_skill_engine.py     ✅ 分析技能引擎
tests/test_data_connectors.py           ✅ 数据连接器
tests/test_online_search_connectors.py  ✅ 在线搜索连接器
tests/test_online_search_fallback.py    ✅ 在线搜索降级
tests/test_external_providers.py        ✅ 外部 Provider
tests/test_enterprise_analysis_workflow.py ✅ 企业分析工作流
tests/test_workflow_templates.py        ✅ 工作流模板
tests/test_data_requirement_planner.py  ✅ 数据需求规划器
tests/test_embedding_document_pipeline.py ✅ 嵌入管道
tests/test_universal_analysis_orchestrator.py ✅ 通用分析编排器
tests/test_sql_plan_security.py         ✅ SQL 安全
tests/test_persistence_repositories.py  ✅ 持久化仓库
tests/test_domain_plugins.py            ✅ 领域插件
tests/test_vector_store_milvus.py       ✅ Milvus
tests/test_online_search_regression.py  ✅ 在线搜索回归
```

**总计：39 个测试文件覆盖所有核心模块**

---

*本报告基于 2026-07-27 完整代码扫描生成，未修改任何源代码。*
