# DataAgent

企业级智能数据分析 Agent 平台

DataAgent 是一个面向企业业务人员的数据分析 Agent 系统。它以大语言模型作为决策引擎，以 Agent Workflow 作为执行框架，以真实数据源、语义层、RAG 知识库和可观测系统作为业务能力底座，让用户可以通过自然语言完成数据检索、分析、图表生成、洞察总结与报告沉淀。

> 项目原则：Real Data Only。前端不生成离线模拟结论，Agent 输出必须来自后端真实接口、真实数据源、在线搜索或 RAG 检索结果。

---

## 1. 项目简介

企业内部的数据分析通常需要业务人员、数据分析师和工程团队反复协作：业务人员提出问题，分析师确认口径，工程师接入数据，再由分析师编写 SQL、清洗数据、制作图表和报告。DataAgent 试图将这个流程收敛为一个可审计、可追踪、可扩展的 Agent 执行闭环。

DataAgent 解决的问题：

| 问题 | DataAgent 的处理方式 |
| --- | --- |
| 业务人员不会写 SQL | 通过 Semantic Layer、Schema 解析和 Text-to-SQL 生成可审核 SQL Plan |
| 数据源分散 | 通过 DataSource、DataAsset、Online Search、RAG 统一接入 |
| 普通 ChatBot 容易幻觉 | 强制真实数据检索、引用来源、SQL 审计和 Retrieval Trace |
| 分析流程不可复现 | AgentTask、Workflow Trace、SQL Audit、Report 持久化 |
| 多领域扩展成本高 | Domain Router + Domain Knowledge YAML + Analysis Skill 复用 |

与普通 ChatBot 的区别：

- ChatBot 主要回答文本；DataAgent 先获取真实数据，再执行分析。
- ChatBot 通常缺少可追踪执行链路；DataAgent 记录 Agent 计划、工具调用、检索来源、SQL 审计和 Trace。
- ChatBot 面向通用问答；DataAgent 面向企业级数据分析闭环：提问 → 规划 → 检索 → 查询 → 分析 → 图表 → 报告。

为什么需要 Agent 架构：

- 数据分析不是一次 LLM 调用，而是多步骤任务，需要 Planner、Tool、Workflow、Memory 和 Error Handling。
- 企业场景需要权限隔离、SQL 安全边界、审计日志和可观测能力。
- 多领域问题需要 Domain Router 与可配置知识层，而不是为每个领域硬编码一个 Agent。

---

## 2. 产品能力

| 能力 | 说明 | 当前实现状态 |
| --- | --- | --- |
| 自然语言分析 | 用户通过中文问题触发分析任务 | 已接入 AIChat 与 Universal Analysis API |
| Domain Router | 根据问题识别金融、游戏、医疗、教育、电商等领域 | 已实现 YAML 配置驱动路由 |
| Agent Runtime | Planner / Executor / Reflection / Checkpoint / Resume 框架 | 已实现运行时骨架与测试 |
| Workflow Template | 趋势、对比、预测、情绪、根因、异常分析模板 | 已实现配置化模板 |
| Text-to-SQL | 基于 Schema 与 Semantic Context 生成 SQL Plan | 已实现基础链路 |
| SQL 安全审计 | SELECT Only、表/字段白名单、敏感字段检测、LIMIT 注入 | 已实现 SQL Plan Audit API |
| 数据源管理 | 用户级 DataSource 创建、测试、Schema、Sample | 已实现 API 与前端 DataCenter |
| 数据资产导入 | 扫描外部 CSV 数据集与 metadata | 已实现 DataAsset Import / Query |
| DuckDB OLAP | 将 CSV 注册为 DuckDB View 并执行只读查询 | 已实现基础查询接口 |
| Online Search | 千帆、TianAPI、ALAPI、Brave/Tavily 配置入口与调用日志 | 已实现 Provider Router 与前端配置 |
| 外部 Provider | 配置化接入 free-api、财经、天气、医疗、基金、OCR 等 | 已有 YAML 配置目录 |
| RAG 知识库 | 文档解析、Chunk、Embedding、Milvus Adapter、RAG Search API | 已实现基础管线 |
| Milvus 向量检索 | Collection Spec、Health、Init、Search Adapter | 已实现适配层，生产部署需安装 pymilvus 与 Milvus 服务 |
| Model Gateway | DeepSeek、Qwen、GLM、Groq 统一管理、路由、健康检查 | 已实现模型目录与 API |
| ChatSession | 历史会话与消息后端持久化 | 已实现 Chat API |
| 报告中心 | 报告列表、详情、导出入口 | 已实现 API 与前端接入 |
| Evaluation | Task Success、SQL Accuracy、Tool Calling、Answer Quality 基础评测 | 已实现基础 API 与测试 |
| Observability | Trace API、Agent 事件、模型调用统计、工具调用记录 | 已实现基础 Trace |
| 权限系统 | JWT、Refresh Token、USER / ADMIN 角色、路由保护 | 已实现 |
| 用户设置 | 默认模型、语言、主题、个人资料、修改密码 | 已实现基础 API 与前端接入 |

---

## 3. 系统架构

```mermaid
flowchart TB
    U["用户 / 业务分析人员"] --> FE["Frontend<br/>React 19 + TypeScript + TailwindCSS"]
    FE --> API["FastAPI API Gateway<br/>/api/v1"]

    API --> AUTH["Auth / ACL<br/>JWT + Role Guard"]
    API --> CHAT["Chat Session<br/>会话与消息持久化"]
    API --> UA["Universal Analysis API<br/>Run / Stream / SQL Plan"]
    API --> AGENT["Agent Runtime<br/>Planner / Executor / Reflection"]
    API --> OBS["Observability<br/>Trace / Token / Logs"]

    UA --> DR["Domain Router<br/>领域识别"]
    UA --> WF["Workflow Template Selector<br/>趋势 / 对比 / 预测 / 情绪 / 根因 / 异常"]
    UA --> RET["Multi-Level Retrieval Router<br/>并行检索"]
    UA --> SKILL["Analysis Skill Engine<br/>Trend / Forecast / Sentiment / Anomaly"]
    UA --> REPORT["Report Agent<br/>结构化报告"]

    RET --> DS["Level 1 企业数据源<br/>SQLite / PostgreSQL-ready"]
    RET --> ASSET["Level 2 数据资产<br/>CSV / metadata / DuckDB"]
    RET --> WEB["Level 3 Online Search<br/>Provider Router"]
    RET --> RAG["Level 4 RAG / Milvus<br/>Knowledge Chunks"]
    RET --> FB["Level 5 Fallback<br/>无数据时显式失败"]

    DS --> SQL["Text-to-SQL + SQL Auditor<br/>SELECT Only / 白名单 / LIMIT"]
    ASSET --> DUCK["DuckDB OLAP"]
    RAG --> EMB["Embedding Pipeline<br/>Deterministic / BGE Provider"]
    RAG --> MILVUS["Milvus Vector Store Adapter"]

    AGENT --> TOOLS["Tool Registry<br/>SQL / Python Analysis / Chart"]
    AGENT --> MEMORY["Memory System<br/>SQLite Store"]
    AGENT --> CHECKPOINT["Checkpoint Store<br/>Resume 边界"]
    AGENT --> MG["Model Gateway<br/>DeepSeek / Qwen / GLM / Groq"]

    MG --> LLM["LLM Providers"]
    OBS --> AUDIT["Audit Store<br/>SQL Plan / Trace / Online Logs"]
```

### 当前真实状态

- 本地后端基于 FastAPI，API 前缀为 `/api/v1`。
- 前端基于 Vite + React 19，开发/生产入口由 `server.ts` 代理到后端。
- 当前仓库未提交 Dockerfile、docker-compose 或 Nginx 配置；容器化部署属于 Roadmap。
- PostgreSQL、Redis、Milvus 均已在配置层和部分适配层中预留；本地默认持久化主要使用 SQLite，OLAP 使用 DuckDB。

---

## 4. Agent 执行流程

以用户问题“分析最近新能源汽车市场趋势”为例：

1. 用户在 AIChat 输入自然语言问题。
2. 前端以 Universal Workflow 模式调用 `/api/v1/universal-analysis/run/stream`。
3. Domain Router 识别领域，例如 `technology` 或 `finance`，并输出结构化 Domain Intent。
4. Data Requirement Planner 判断是否需要企业数据、领域数据资产、在线搜索和 RAG 引用。
5. Retrieval Router 并行尝试多层检索：
   - Level 1：已接入企业数据源
   - Level 2：领域 CSV / metadata 数据资产
   - Level 3：在线搜索 Provider
   - Level 4：RAG / Milvus 知识库
   - Level 5：Fallback，若无真实数据则显式失败
6. 如果需要结构化查询，Text-to-SQL 结合 Schema 与 Semantic Layer 生成 SQL Plan。
7. SQL Plan Auditor 执行只读校验、表字段白名单校验、敏感字段检测和 LIMIT 控制。
8. DuckDB / 数据源连接器执行真实数据查询。
9. Analysis Skill Engine 执行趋势、对比、预测、情绪、异常或根因分析。
10. Chart Tool 生成结构化图表配置。
11. Report Agent 生成结构化报告，包含分析结论、证据、图表和引用来源。
12. Trace、SQL Audit、Online Search Log、Report、Chat Message 被持久化，供用户复查。

---

## 5. 技术栈

| 层级 | 技术 |
| --- | --- |
| Frontend | React 19、TypeScript、Vite、TailwindCSS、lucide-react、SSE Fetch Stream |
| Backend | Python 3.14+、FastAPI、Pydantic Settings、AsyncIO、HTTPX、PyYAML |
| Agent | Agent Runtime、Planner / Executor / Reflection、Checkpoint、Tool Registry、Workflow Template |
| LLM Gateway | DeepSeek V4 Pro、DeepSeek V4 Flash、Qwen 3.6 Flash、GLM 4.7 Flash、Groq fallback |
| Data | SQLite、本地 Repository、PostgreSQL-ready 配置、DuckDB、Pandas |
| Cache / State | Redis 配置与 Redis Cache 接口；本地默认仍以 SQLite 为主 |
| RAG | Document Parser、Chunker、Embedding Pipeline、BGE Provider、Milvus Adapter、RAG Search |
| Security | JWT、Role Guard、ACL、SQL Plan Auditor、File Whitelist、Audit Log |
| Evaluation | Evaluation Runs、Metrics、YAML Test Cases、Agent Trace 评分基础 |
| Observability | Trace API、AgentTask Events、Online Search Logs、SQL Audit Records |
| Infrastructure | 当前仓库未包含 Docker / Nginx 编排文件；生产容器化待补齐 |

---

## 6. 核心模块说明

### Agent Engine

位置：`backend/app/runtime`、`backend/app/agents`、`backend/app/agent_tasks`

Agent Engine 提供 Agent 生命周期、状态、上下文、Checkpoint、Planner、Executor 和 Reflection 节点。`LangGraphAgentRuntime` 以图式 Runtime 组织 Planner / Executor / Reflection，支持最大步数、节点重试和 Resume 边界。

解决的问题：

- 避免将 LLM 调用写成一次性脚本。
- 将计划、执行、反思、工具调用拆成可测试节点。
- 为长任务恢复、失败重试、Trace 记录预留统一边界。

### Universal Analysis

位置：`backend/app/universal_analysis`、`backend/app/data_intelligence`

Universal Analysis 是当前多领域分析链路的主入口。它整合 Domain Router、Workflow Template、Data Connector、Analysis Skill、Chart Tool 和 Report Agent。在线搜索模式下会进入 Data Intelligence Service，尝试多层检索和数据融合。

解决的问题：

- 不为金融、游戏、医疗等领域分别创建独立 Agent。
- 通过配置化领域知识和通用分析技能复用同一套执行链。
- 前端可通过 SSE 展示领域路由、数据检索和最终结果。

### Data Warehouse / Data Layer

位置：`backend/app/data_layer`、`backend/app/datasources`、`backend/app/data_assets`

Data Layer 负责数据库连接、Schema 解析、数据采样、DuckDB OLAP、Redis Cache 接口和数据资产扫描。当前本地持久化以 SQLite 为主，`Settings` 中保留 PostgreSQL、Redis、DuckDB 配置。

解决的问题：

- 数据源从前端展示对象变成可测试、可查询的后端资源。
- CSV 数据资产通过 DuckDB 注册为临时视图后执行只读分析。
- Schema 自动解析为 Text-to-SQL 和 SQL 审计提供上下文。

### Semantic Layer

位置：`backend/app/semantic`

Semantic Layer 由 `schema.yaml`、`metrics.yaml`、`business_rules.yaml` 与服务层组成，为 Text-to-SQL 提供业务指标、字段含义和规则上下文。

解决的问题：

- 避免 LLM 只凭字段名猜业务含义。
- 将指标口径、业务规则和字段映射前置到 SQL 生成阶段。
- 为多领域 metric registry 扩展提供配置基础。

### Knowledge Base / RAG

位置：`backend/app/rag`、`backend/app/document_processing`、`backend/app/embeddings`、`backend/app/vector_store`

RAG 管线包含文档扫描、解析、Chunk、Embedding、Milvus Collection 管理和 Search Service。Embedding Provider 支持本地 deterministic 开发实现和 BGE Provider；Milvus 通过懒加载 `pymilvus` 的 Adapter 接入，便于本地后端在未启动 Milvus 时仍可运行。

解决的问题：

- 将行业知识、企业文档和历史分析记忆作为 Agent 上下文。
- 通过来源、domain、document_id、chunk_id 和 score 追踪引用。
- 降低无来源回答和领域知识幻觉。

### Tool System

位置：`backend/app/tools`

Tool System 包含 SQL Tool、Python Analysis Tool、Chart Tool 和 Tool Registry。业务 Agent 通过工具接口调用外部能力，而不是直接耦合数据库、Pandas 或图表实现。

解决的问题：

- Agent 与工具执行解耦。
- 工具结果可以进入 Trace 和 Evaluation。
- 后续可按 MCP 或独立工具服务扩展。

### Security System

位置：`backend/app/auth`、`backend/app/security`、`frontend/auth`

Security System 包含 JWT 登录、Refresh Token、USER / ADMIN 角色、前端路由保护、DataSource ACL、文件导入白名单、SQL 安全审计和审计记录持久化。

解决的问题：

- 普通用户与管理员页面和 API 权限隔离。
- 防止任意文件路径导入。
- 限制 SQL 写操作、跨库访问、系统表访问和敏感字段泄露。

### Evaluation System

位置：`backend/app/evaluation`、`backend/tests/test_evaluation_system.py`

Evaluation System 提供测试用例加载、指标计算和 Evaluation Run API。当前指标覆盖 Task Success、SQL Accuracy、Tool Calling Accuracy 和 Answer Quality 的基础评测。

解决的问题：

- 将 Agent 输出从“看起来对”变成可测试对象。
- 为回归测试和模型/Prompt 迭代提供评分基础。

### Observability

位置：`backend/app/observability`、`backend/app/api/v1/trace.py`

Observability 层记录用户输入、Agent 计划、模型调用、工具调用、参数、结果、Token、耗时和 Trace。前端已接入 Trace 查看入口，管理员控制台可查看平台侧状态。

解决的问题：

- 分析结论可追溯。
- 失败原因可定位。
- 便于后续做性能优化、成本分析和审计。

---

## 7. 数据分析 Pipeline

```mermaid
flowchart LR
    Q["User Query"] --> D["Domain Understanding"]
    D --> P["Data Requirement Planning"]
    P --> S["Data Source Selection"]
    S --> R["Data Retrieval"]
    R --> SQL["SQL Generation / SQL Audit"]
    SQL --> A["Data Analysis"]
    A --> I["Insight Generation"]
    I --> V["Visualization"]
    V --> F["Final Answer / Report"]
```

当前 Pipeline 的核心约束：

- 没有真实数据时不生成模拟结论。
- 需要引用的问题必须返回 citations，否则降级为失败或提示缺少数据。
- SQL 先审计后执行。
- Workflow Trace 保留每个关键节点状态。

---

## 8. RAG 架构

```mermaid
flowchart TB
    DOC["Document / Markdown / PDF / Text"] --> PARSER["Parser"]
    PARSER --> CHUNK["Chunker"]
    CHUNK --> EMB["Embedding Pipeline<br/>Deterministic / BGE"]
    EMB --> MILVUS["Milvus Collection"]
    QUERY["User Query"] --> QEMB["Query Embedding"]
    QEMB --> RET["Retriever"]
    MILVUS --> RET
    RET --> RERANK["Reranker Boundary<br/>当前为检索评分，生产可接专用 Reranker"]
    RERANK --> FUSION["Context Fusion"]
    FUSION --> LLM["LLM / Agent Analysis"]
```

为什么使用 RAG：

- 通用模型不一定知道企业私有知识和最新行业资料。
- RAG 可以把真实文档片段、来源 URL、领域标签和相似度分数注入 Agent 上下文。
- 通过 citations 和检索分数，降低“无依据总结”的风险。

当前实现边界：

- Milvus Adapter 与 Collection 初始化接口已实现。
- 本地开发可使用 deterministic embedding；生产建议切换 BGE 或企业统一 Embedding 服务。
- 专用 Reranker 仍属于后续增强项，目前主要依赖向量检索分数和数据融合评分。

---

## 9. 安全设计

### SQL 安全

位置：`backend/app/security/sql.py`

已实现策略：

- 只允许 `SELECT`。
- 禁止 `INSERT`、`UPDATE`、`DELETE`、`DROP`、`ALTER`、`CREATE`、`ATTACH`、`PRAGMA` 等关键字。
- 禁止多语句 SQL。
- 禁止跨库或 schema-qualified 表访问。
- 禁止系统表访问。
- 表名必须在 Schema 白名单中。
- 字段必须在字段白名单中，禁止 `SELECT *`。
- 检测敏感字段，例如 password、secret、token、api_key、email、phone 等。
- 自动注入或收敛 `LIMIT`，默认最大 1000。
- SQL Plan 审核记录持久化，普通用户只能查看自己的记录，管理员可查看全部。

### 权限与隔离

- JWT Access Token + Refresh Token。
- USER / ADMIN 双角色。
- 前端路由级保护，不只隐藏按钮。
- DataSource ACL：用户只能访问自己的数据源，管理员可全局查看。
- 文件导入受 `DATAAGENT_FILE_IMPORT_ALLOWED_ROOTS` 白名单限制。

### 审计

- SQL Plan Audit 存储于应用状态库。
- Online Search 调用日志可查询。
- Trace API 支持按任务查看执行过程。
- `backend/app/security/audit_log.py` 提供 SHA256 审计链基础能力。

---

## 10. SSE 实时交互

前端 AIChat 支持两种模式：

| 模式 | 后端接口 | 说明 |
| --- | --- | --- |
| Agent Runtime | `/api/v1/agent/tasks`、`/api/v1/agent/tasks/{task_id}/events` | 保留 AgentTask 事件闭环 |
| Universal Workflow | `/api/v1/universal-analysis/run/stream` | 多领域分析、检索、报告链路 |

Universal Workflow 当前 SSE 事件包括：

- `domain_routed`
- `data_retrieved`
- `analysis_complete`
- `result`
- `error`

前端通过 Fetch ReadableStream 解析 `text/event-stream`，并在出错时展示后端错误信息，不生成离线模拟回答。

---

## 11. 项目结构

```text
DataAgent
├── backend
│   ├── app
│   │   ├── agents                  # Analyst / SQL / Report Agent
│   │   ├── agent_tasks             # AgentTask 持久化与事件
│   │   ├── analysis                # 趋势、对比、预测、情绪、异常、根因分析技能
│   │   ├── api/v1                  # FastAPI v1 路由
│   │   ├── auth                    # JWT、用户、密码与角色
│   │   ├── chat_sessions           # 会话与消息
│   │   ├── compliance              # 协议与合规记录
│   │   ├── core                    # Settings 与 Logging
│   │   ├── data                    # Data Connector Layer
│   │   ├── data_analysis           # NLU、Text-to-SQL、分析 Pipeline
│   │   ├── data_assets             # 数据资产扫描、导入、DuckDB 查询
│   │   ├── data_intelligence       # Multi-Level Retrieval、Fusion、Validation
│   │   ├── data_layer              # PostgreSQL / DuckDB / Redis 基础连接
│   │   ├── datasources             # 用户数据源服务
│   │   ├── document_processing     # 文档解析与 Chunk
│   │   ├── domain                  # 多领域知识配置、路由、加载器
│   │   ├── embeddings              # Embedding Provider 与 Pipeline
│   │   ├── evaluation              # 评测指标与用例
│   │   ├── external_providers      # 配置化外部数据 Provider
│   │   ├── memory                  # Memory Store
│   │   ├── models                  # Model Gateway、Router、Provider
│   │   ├── observability           # Trace
│   │   ├── online_search           # 在线搜索配置与调用日志
│   │   ├── rag                     # RAG 导入与检索
│   │   ├── reports                 # 报告服务
│   │   ├── runtime                 # Agent Runtime、Checkpoint、Graph Runtime
│   │   ├── security                # SQL 审计、ACL、文件白名单
│   │   ├── semantic                # schema.yaml / metrics.yaml / business_rules.yaml
│   │   ├── tools                   # SQL、Python Analysis、Chart Tool
│   │   ├── universal_analysis      # 通用多领域分析编排器
│   │   ├── vector_store            # Milvus Adapter 与 Collection
│   │   └── workflow_templates      # YAML Workflow 模板
│   └── tests                       # 后端测试
├── frontend
│   ├── api                         # 前端 API Client
│   ├── auth                        # AuthProvider、权限判断、Token 存储
│   ├── components                  # Sidebar、Navbar、ProtectedView
│   ├── pages                       # AIChat、DataCenter、Report、Admin、Profile、Settings
│   └── preferences                 # 语言、主题、默认模型偏好
├── docs
│   └── superpowers                 # 设计与计划文档
├── data                            # 项目内数据目录
├── server.ts                       # 前端 Express 代理服务器
├── vite.config.ts
├── package.json
└── README.md
```

---

## 12. API 示例

所有接口默认前缀：`/api/v1`。

### Health

```http
GET /api/v1/health
```

### Auth

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "identifier": "admin@example.com",
  "password": "your-password"
}
```

### Universal Analysis：查看能力

```http
GET /api/v1/universal-analysis/capabilities
Authorization: Bearer <access_token>
```

### Universal Analysis：SSE 流式分析

```http
POST /api/v1/universal-analysis/run/stream
Accept: text/event-stream
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "question": "当前最火的游戏",
  "allow_online_search": true,
  "online_search_config": {
    "provider": "auto"
  }
}
```

SSE 响应示意：

```text
event: domain_routed
data: {"domain":"gaming","intent":"trend_analysis"}

event: result
data: {"question":"当前最火的游戏","citations":[...],"report":{...}}
```

### SQL Plan 审计

```http
POST /api/v1/universal-analysis/sql-plan
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "question": "分析今年销售下降原因",
  "datasource_id": "ds_xxx"
}
```

### RAG 检索

```http
POST /api/v1/rag/search
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "query": "新能源车市场趋势",
  "domain": "technology",
  "top_k": 5
}
```

### 数据资产查询

```http
POST /api/v1/data-assets/{dataset_id}/query
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "sql": "SELECT date, revenue FROM asset_xxx LIMIT 100"
}
```

---

## 13. 部署与启动

### 环境要求

| 依赖 | 版本 |
| --- | --- |
| Python | 3.14+ |
| uv | 建议使用 |
| Node.js | 22+ 推荐 |
| npm | 与 Node 配套 |
| Milvus | 可选，使用 RAG/Milvus 时需要 |
| Redis | 可选，生产缓存与实时状态建议启用 |
| PostgreSQL | 可选，生产持久化建议启用 |

### 配置环境变量

复制 `.env.example` 到 `.env`，并填入本地配置：

```bash
cp .env.example .env
```

关键变量：

```env
DATAAGENT_JWT_SECRET="replace-with-a-long-random-local-secret"
DATAAGENT_BOOTSTRAP_ADMIN_USERNAME=""
DATAAGENT_BOOTSTRAP_ADMIN_EMAIL=""
DATAAGENT_BOOTSTRAP_ADMIN_PASSWORD=""

DATAAGENT_DEEPSEEK_API_KEY=""
DATAAGENT_QWEN_API_KEY=""
DATAAGENT_GLM_API_KEY=""
DATAAGENT_GROQ_API_KEY=""

DATAAGENT_ONLINE_SEARCH_PROVIDER="auto"
DATAAGENT_BAIDU_QIANFAN_SEARCH_API_KEY=""
DATAAGENT_TIANAPI_HOT_RANK_API_KEY=""
DATAAGENT_ALAPI_HOT_RANK_API_KEY=""

DATAAGENT_MILVUS_URI="http://localhost:19530"
DATAAGENT_EMBEDDING_PROVIDER="deterministic"
DATAAGENT_DUCKDB_PATH=":memory:"
```

请不要提交真实 API Key。

### 启动后端

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 启动前端

```bash
npm install
npm run dev
```

默认访问：

```text
http://localhost:3000
```

### Docker / Nginx

当前仓库未包含 Dockerfile、docker-compose 或 Nginx 配置。生产部署建议补齐：

- Frontend 静态资源构建与 Nginx 托管。
- Backend Uvicorn/Gunicorn 容器。
- PostgreSQL、Redis、Milvus、etcd、MinIO 编排。
- 环境变量分层：local / staging / production。

---

## 14. 测试

当前仓库包含：

- 后端 pytest 测试文件：约 50 个。
- 前端 TypeScript / API 测试文件：3 个。
- 覆盖模块包括 Auth、Model Gateway、Agent Runtime、DataSource、DataAsset、RAG、Vector Store、Universal Analysis、Online Search、SQL Audit、Trace、Evaluation 等。

常用命令：

```bash
cd backend
uv run pytest
```

```bash
npm run lint
npm run build
```

---

## 15. 性能与工程亮点

以下为基于当前代码结构可确认的工程能力，不包含未实测的吞吐或延迟指标：

- Agent + Harness + Workflow + Durable + Loop：以 Agent Runtime、Tool Registry、Workflow Template、Checkpoint 和 Trace 构成可复现执行链。
- 多模型网关：DeepSeek、Qwen、GLM、Groq 统一纳入 Model Catalog 与模型健康检查，支持按任务类型路由。
- 多级检索：企业数据源、领域数据资产、在线搜索、RAG/Milvus 和 Fallback 被统一纳入 Retrieval Router。
- 并行检索：Retrieval Router 使用 `asyncio.gather` 并行获取候选数据源。
- 数据可信度：Data Fusion 层输出来源、可信度、新鲜度、去重和失败原因。
- SQL 安全边界：SQL Plan 在执行前进行只读、白名单、敏感字段和 LIMIT 审计。
- 实时交互：AIChat 通过 SSE 展示 Universal Workflow 执行过程。
- 配置化多领域：领域知识由 YAML 配置驱动，新增领域不需要改核心 Agent。
- 真实数据原则：无数据时明确失败，不由前端生成假分析。

---

## 16. 当前边界

DataAgent 已具备完整 MVP 骨架和多项真实链路，但距离企业生产上线仍有以下待增强项：

- 根 README 更新前，部分源码中文字符串存在编码乱码，需要持续清理。
- PostgreSQL Repository 与 Alembic 迁移尚未完整落地，本地默认仍偏 SQLite。
- Redis 目前更多是配置和缓存接口，SSE 缓存、分布式锁、Agent 状态缓存仍需深化。
- Milvus Adapter 已实现，但生产需要明确安装 `pymilvus`、启动 Milvus 服务并初始化 Collection。
- 专用 Reranker 尚未正式接入。
- Docker / Nginx / Compose 部署文件尚未提交。
- Durable Workflow 的失败节点重放、后台队列、长任务恢复仍是增强项。

---

## 17. Roadmap

### V1：MVP 已有能力

- FastAPI 后端与 React 前端。
- JWT 登录、USER / ADMIN 权限。
- DataSource、DataAsset、Online Search、RAG 基础接入。
- Universal Analysis API 与 AIChat SSE。
- SQL Plan Audit。
- Model Gateway。
- ChatSession、Report、Trace、Evaluation 基础能力。

### V2：工程增强

- 清理前后端中文乱码。
- 完善 Multi-Level Retrieval 与 Data Fusion 的前端可视化。
- DataAsset 自动 Schema 语义生成。
- RAG 引用准确率评测。
- Report 版本管理与 Markdown / HTML / PDF 导出。
- Redis 缓存与短期记忆正式落地。

### V3：生产化

- PostgreSQL Repository、Alembic migration、连接池。
- Milvus 生产 Collection 初始化、批量导入、重试与监控。
- 专用 Reranker。
- Docker Compose / Kubernetes 部署。
- 审计日志不可篡改存储。
- 企业级数据权限策略与字段脱敏策略。

---

## 18. 适合展示的项目关键词

- Universal Data Analyst Agent
- Agent + Harness + Workflow + Durable + Loop
- Multi-Level Retrieval
- Domain Router
- Semantic Layer
- Text-to-SQL
- SQL Audit
- RAG / Milvus
- Model Gateway
- SSE Streaming
- Observability
- Evaluation
