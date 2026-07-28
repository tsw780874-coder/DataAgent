<div align="center">
<img src="https://img.shields.io/badge/UDIA-Data%20Intelligence-0052CC?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyNCIgaGVpZ2h0PSIyNCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IndoaXRlIiBzdHJva2Utd2lkdGg9IjIiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCI+PGNpcmNsZSBjeD0iMTIiIGN5PSIxMiIgcj0iMTAiLz48cGF0aCBkPSJNMTIgMTZ2LTQiLz48cGF0aCBkPSJNMTIgOGgtLjAxIi8+PC9zdmc+&logoColor=white&labelColor=1a1a2e" alt="UDIA" />
<br />

<img src="https://img.shields.io/badge/状态-预发布-orange?style=for-the-badge" alt="状态: 预发布" />
<img src="https://img.shields.io/badge/完成度-60%25-yellow?style=for-the-badge" alt="完成度: 60%" />
<img src="https://img.shields.io/badge/许可证-MIT-green?style=for-the-badge" alt="许可证: MIT" />

<br />
<br />

<h1>UDIA — 通用数据分析智能体</h1>

<p>
  <em>企业级自然语言数据分析智能平台。<br />
  从问题到洞察 — 路由、检索、融合、分析、可视化，一站式智能体流水线。</em>
</p>

</div>

---

## 🧠 什么是 UDIA？

UDIA（Universal Data Analyst Agent）是一个企业级 **NL²SQL + 智能体分析** 平台，将自然语言问题转化为多源数据检索、智能融合、自动分析和丰富的可视化——全部通过单一对话界面完成。

**设计理念：** Agent + Harness + Workflow + Durable + Loop

| 能力 | 说明 |
|---|---|
| 🔀 **领域路由** | 自动将查询路由到 11 个领域专属分析器（企业、金融、游戏等） |
| 🔍 **混合检索** | 多级并行检索：SQL → DuckDB OLAP，向量 → Milvus，网络 → Tavily/Brave，API → 外部数据源 |
| 🧩 **数据融合** | 可信度评分、新鲜度加权、去重、跨源冲突检测 |
| 📊 **自动分析** | 趋势检测、异常检测、统计摘要、自然语言生成洞察 |
| 📈 **丰富输出** | 图表（ECharts/Plotly）、格式化报告、可导出结果（Markdown/PDF/HTML） |
| 🔐 **企业就绪** | JWT 认证、基于角色的访问控制、SQL 安全审计、审计日志、数据源 ACL |

---

## 🛠 技术栈

### 后端

<img src="https://img.shields.io/badge/Python-FFD43B?style=for-the-badge&logo=python&logoColor=blue" />
<img src="https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
<img src="https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=Pydantic&logoColor=white" />
<img src="https://img.shields.io/badge/Duckdb-000000?style=for-the-badge&logo=Duckdb&logoColor=yellow" />
<img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" />
<img src="https://img.shields.io/badge/Sqlite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
<img src="https://img.shields.io/badge/redis-%23DD0031.svg?&style=for-the-badge&logo=redis&logoColor=white" />
<img src="https://img.shields.io/badge/Milvus-00A1EA?style=for-the-badge&logo=milvus&logoColor=white" />
<img src="https://img.shields.io/badge/-HuggingFace-FDEE21?style=for-the-badge&logo=HuggingFace&logoColor=black" />
<img src="https://img.shields.io/badge/langchain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white" />
<img src="https://img.shields.io/badge/PyTest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" />
<img src="https://img.shields.io/badge/JWT-000000?style=for-the-badge&logo=JSON%20web%20tokens&logoColor=white" />

### 前端

<img src="https://img.shields.io/badge/TypeScript-007ACC?style=for-the-badge&logo=typescript&logoColor=white" />
<img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" />
<img src="https://img.shields.io/badge/Vite-B73BFE?style=for-the-badge&logo=vite&logoColor=FFD62E" />
<img src="https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white" />
<img src="https://img.shields.io/badge/Motion-0055FF?style=for-the-badge&logo=framer&logoColor=white" />
<img src="https://img.shields.io/badge/Lucide-F56565?style=for-the-badge&logo=lucide&logoColor=white" />

### LLM 网关

<img src="https://img.shields.io/badge/deepseek-1477D1?style=for-the-badge&logo=&logoColor=white" />
<img src="https://img.shields.io/badge/Google%20Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white" />
<img src="https://img.shields.io/badge/Groq-00B4D8?style=for-the-badge&logo=groq&logoColor=white" />
<img src="https://img.shields.io/badge/Claude-D97757?style=for-the-badge&logo=claude&logoColor=white" />
<img src="https://img.shields.io/badge/ollama-000000?style=for-the-badge&logo=ollama&logoColor=white" />

### DevOps

<img src="https://img.shields.io/badge/Docker-2CA5E0?style=for-the-badge&logo=docker&logoColor=white" />
<img src="https://img.shields.io/badge/Github%20Actions-282a2e?style=for-the-badge&logo=githubactions&logoColor=367cfe" />

---

## 📂 项目结构

```
DataAgent/
├── backend/                          # Python 后端 (FastAPI)
│   └── app/
│       ├── api/v1/                    # 18 个路由模块 + 聚合路由器
│       ├── agents/                    # 智能体实现（Analyst, SQL, Report, DataAnalyst）
│       ├── runtime/                   # AgentRuntime(ABC) + 检查点 + 状态机
│       ├── workflows/                 # WorkflowEngine(ABC) + DataAnalysisWorkflow
│       ├── models/                    # LLM 网关（路由、重试、降级、计费）
│       ├── tools/                     # SQL、Python、Chart 工具 + ToolRegistry
│       ├── data/connectors/           # 9 种数据连接器（CSV、Parquet、DB、API……）
│       ├── data_layer/                # DuckDB OLAP、PostgreSQL、Redis、SQLite、采样器
│       ├── data_analysis/             # NLU、Text2SQL、趋势、异常、报告、图表
│       ├── data_intelligence/         # 并行检索 + 融合 + 降级
│       ├── universal_analysis/        # 编排器（推荐分析路径）
│       ├── domain/                    # 领域配置（11 个 YAML 配置）
│       ├── domains/                   # 领域插件（1 个激活 + 4 个占位）
│       ├── semantic/                  # 语义层（YAML 指标、规则、字段映射）
│       ├── evaluation/                # 4 维度评估系统
│       ├── rag/                       # RAG 搜索 + 管道
│       ├── vector_store/              # Milvus 集成
│       ├── embeddings/                # 嵌入提供商（Deterministic + BGE）
│       ├── memory/                    # 记忆系统（SQLite 存储）
│       ├── online_search/             # Tavily、Brave、百度、天行搜索
│       ├── auth/                      # JWT 认证 + 用户管理
│       ├── security/                  # SQL 审计、数据源 ACL、审计日志
│       ├── observability/             # 追踪记录（Agent、Retrieval、RAG、Fusion）
│       ├── document_processing/       # 文档分块、解析、摄取
│       └── core/                      # 配置（pydantic-settings）、日志
│
├── frontend/                          # React SPA
│   ├── pages/                         # 12 个页面组件
│   ├── components/                    # 6 个可复用 UI 组件
│   ├── api/                           # 16 个 API 客户端模块
│   ├── auth/                          # AuthProvider + 权限 + 存储
│   └── preferences/                   # PreferencesProvider
│
├── data/                              # SQLite 数据库（已 gitignore）
├── docs/                              # 文档
├── assets/                            # 静态资源
└── server.ts                          # 开发服务器（Express + Vite + Gemini 演示）
```

---

## 🚀 快速开始

### 环境要求

<img src="https://img.shields.io/badge/Python-%3E%3D3.14-blue?style=flat-square&logo=python" alt="Python >= 3.14" />
<img src="https://img.shields.io/badge/Node.js-LTS-green?style=flat-square&logo=nodedotjs" alt="Node.js LTS" />
<img src="https://img.shields.io/badge/uv-包管理器-purple?style=flat-square" alt="uv" />

### 1. 克隆项目与环境配置

```bash
git clone <仓库地址>
cd DataAgent

# 复制环境变量模板
cp .env.example .env
# 编辑 .env 填入你的 API 密钥和配置
```

### 2. 后端启动

```bash
# 安装 Python 依赖
uv sync

# 启动 FastAPI 服务
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. 前端启动

```bash
# 安装 Node.js 依赖
npm install

# 启动 Vite 开发服务器
npm run dev
```

### 4. 验证

```bash
# 后端健康检查
curl http://localhost:8000/api/v1/health

# 前端
open http://localhost:5173
```

---

## 📡 API 一览

| 端点分组 | 前缀 | 说明 |
|---|---|---|
| 🩺 健康检查 | `GET /api/v1/health` | 服务标识与存活检测 |
| 🔐 认证 | `/api/v1/auth/*` | 登录、注册、令牌刷新 |
| 🤖 智能体任务 | `/api/v1/agent/tasks` | 经典分析流水线 |
| 🌐 通用分析 | `/api/v1/universal-analysis/*` | **⭐ 推荐** — 编排器路径 |
| 📊 数据情报 | `/api/v1/data-intelligence/*` | 多源检索 + 融合 |
| 📈 数据资产 | `/api/v1/data-assets/*` | 注册与查询数据集 |
| 📝 报告 | `/api/v1/reports/*` | 报告增删改查 + 导出 |
| 📋 对话会话 | `/api/v1/chat-sessions/*` | 会话管理 |
| 🔍 RAG | `/api/v1/rag/*` | 检索增强生成 |
| 📚 向量存储 | `/api/v1/vector-store/*` | Milvus 集合管理 |
| 🛡 管理 | `/api/v1/admin/*` | 用户管理、系统配置 |

---

## 🔄 两条分析路径

| 维度 | 经典路径 (AnalystAgent) | 通用路径 (Orchestrator) ⭐ |
|---|---|---|
| 入口 | `POST /api/v1/agent/tasks` | `POST /api/v1/universal-analysis/run` |
| 领域路由 | `NLU.parse()` | `DomainRouter.route()` |
| 数据获取 | 单源 SQLite | 多级并行检索 |
| 分析引擎 | `PandasAnalyzer` | `AnalysisSkillEngine` |
| 数据融合 | 无 | 可信度 + 新鲜度 + 去重 + 冲突检测 |
| 检索可见性 | 不透明 | SSE 流式进度推送 |
| 状态 | **仅维护** | **活跃开发中** |

---

## 🎯 项目具体内容

UDIA 围绕 **"用户自然语言提问 → 多源数据检索 → 智能融合 → 自动化分析 → 可视化报告"** 这条端到端链路，构建了以下核心子系统：

### 1. 智能体系统（Agent System）

基于 `AgentRuntime(ABC)` 抽象运行时，实现四个专业化智能体协同工作：

| 智能体 | 职责 | 输入 | 输出 |
|---|---|---|---|
| **AnalystAgent** | 经典分析路径：意图解析 → SQL 生成 → 执行分析 | 自然语言 + 数据源 ID | 分析报告 + 图表 |
| **SQLAgent** | Text-to-SQL：语义上下文注入 → LLM 生成 SQL → 安全审计 | 自然语言 + 表 Schema | 审计通过的 SQL |
| **ReportAgent** | 报告聚合：融合分析结果、图表、洞察生成格式化报告 | 多维度分析结果 | Markdown/HTML/PDF 报告 |
| **DataAnalystAgent** | 数据探查：自动 Schema 发现、采样、描述性统计 | 数据集引用 | 数据画像 + 推荐分析方向 |

### 2. 数据情报层（Data Intelligence — 核心创新）

```
五级检索：Enterprise Data → Domain DB → Web Search → RAG → Fallback (明确拒绝)
```

- **RetrievalRouter**：`asyncio.gather` 并行驱动多数据源，自动选择最优检索策略
- **DataFusionEngine**：多源 DataFrame 融合 — 可信度评分 + 新鲜度加权 + 来源去重 + 冲突检测
- **FallbackStrategy**："诚实降级"模式 — 数据不可用时明确报错或返回空，**绝不生成假数据**

### 3. 领域路由与语义层

- **11 个领域 YAML 配置**（企业 / 金融 / 游戏 / 娱乐 / 电商 / 医疗 / 教育 / 政务 / 制造 / 物流 / 通用）
- **YAML 驱动语义层**：`metrics.yaml` + `business_rules.yaml` + `schema.yaml` → 领域上下文注入 Text-to-SQL
- **领域插件系统**：`DomainPlugin(ABC)` — 支持自定义领域处理逻辑

### 4. 模型网关

多 Provider 统一路由层，支持 **路由 / 重试 / 降级 / 计费**：

- Provider：DeepSeek / Groq / Qwen / GLM / Gemini / Claude / Ollama
- 按任务类型自动选择最优模型（SQL 生成用性价比模型 / 报告撰写用强推理模型）
- 失败自动切换备用 Provider

### 5. 安全与合规

- **SQL 安全审计**：`SqlPlanAuditor` — SELECT-only 强制、关键词拦截、`SELECT *` 禁止、LIMIT 上限、敏感字段检测（身份证/手机/密码/token）
- **数据源 ACL**：按用户隔离数据源访问权限
- **审计日志**：哈希链防篡改
- **密钥管理**：全部走 `Settings` 类（pydantic-settings），零硬编码

### 6. 前端交互

12 个页面：Landing → 登录/注册 → 工作台 → AIChat（双模式分析）→ 数据中心 → 报告中心 → 智能体广场 → 管理后台 → 设置 → 个人资料 → 开发者门户

---

## ✨ 项目特色

### 一、双引擎分析架构

| 维度 | Legacy 引擎 (AnalystAgent) | Universal 引擎 (Orchestrator) ⭐ |
|---|---|---|
| 定位 | 稳定、单源、快速 | 多源、智能、全面 |
| 检索方式 | 单 SQLite 直查 | 5 级并行混合检索 |
| 分析深度 | 趋势 + 异常 + 统计 | 趋势 + 异常 + 统计 + 语义洞察 + 交叉验证 |
| 数据融合 | ❌ | ✅ 可信度 + 新鲜度 + 去重 + 冲突 |
| 适用场景 | 内部 SQLite 快速查询 | 跨系统、跨域复杂分析 |

> 两条路径共享底层 NLU、Text2SQL、ReportGenerator 组件，各自独立演进，互不干扰。

### 二、从"单一 SQL"到"全网数据"的检索能力

与传统 BI 工具不同，UDIA 的通用分析路径可在一次查询中同时调度：

- 📊 **结构化数据库** — 企业 SQLite / PostgreSQL（经语义层翻译为精确 SQL）
- 🔍 **向量知识库** — Milvus 语义检索（RAG 增强）
- 🌐 **互联网实时信息** — Tavily / Brave / 百度 / 天行搜索
- 🔗 **外部 API** — 配置驱动的 ExternalProvider（金融数据、行业数据等）

### 三、YAML 驱动零代码扩展

添加新领域只需编写三个 YAML 文件：

```yaml
# domain/configs/healthcare.yaml
domain: healthcare
metrics:
  - name: patient_retention_rate
    formula: "return_visits / total_patients * 100"
business_rules:
  - "CT 检查结果 > 临界值时标记为紧急"
schema:
  patients: { columns: [id, age, gender, diagnosis, visit_date, ...] }
```

无需编写一行 Python 代码即可让智能体理解新领域的业务逻辑。

### 四、全链路可观测

每条分析请求自动生成 Trace，覆盖 **Agent → Domain → Retrieval → RAG → Fusion → Analysis → Report** 全链路 7 个阶段，支持按 `task_id` 追溯每一步耗时与中间结果。

### 五、安全即架构（Security by Design）

SQL 审计不是事后补丁，而是内嵌在每次查询执行前的**必经环节** — 整个系统不存在绕过审计执行 SQL 的路径。

---

## 🧗 项目难点

### 难点 1：多源异构数据的实时融合

**问题：** DuckDB OLAP 返回结构化表格、Milvus 返回非结构化向量、Web Search 返回自然语言片段、External API 返回 JSON — 四种完全不同结构的数据需要在毫秒级完成求交、去重、冲突检测和可信度评分。

**当前方案：**
- `RetrievalRouter` 通过 `asyncio.gather` 并行发出请求，减少串行等待
- `DataFusionEngine` 将异构结果统一转为带元信息的 DataFrame，在列级别做 schema 对齐
- 来源标注 `source` 标签贯穿全程，确保每条结论可追溯到原始数据行

### 难点 2：领域路由与语义映射的准确性

**问题：** 用户问"这个季度的增长怎么样" — 需要推断"这个季度"指 Q3 2026、"增长"可能对应 revenue_growth 或 user_growth、"哪个数据源"需要根据领域路由判断。

**当前方案：**
- `SemanticLayer` 加载领域 YAML 配置，将模糊的自然语言映射到具体指标名和字段名
- `DomainRouter.route()` 基于关键词 + 向量相似度 + 数据源可用性三重匹配选择领域
- 语义消歧通过 LLM 在上下文窗口内完成（注入全部可用的 metrics + business_rules + schema）

### 难点 3：LLM 生成 SQL 的安全性与正确性

**问题：** LLM 生成的 SQL 可能包含注入攻击、删除操作、超大数据量查询、错误的 JOIN 逻辑。

**当前方案：**
- `SqlPlanAuditor` 在 SQL 生成后、执行前做**确定性安全检查**（不依赖 LLM 自检）
- 7 层审计：SELECT-only → 多语句拒绝 → 关键词拦截 → 表/列白名单 → `SELECT *` 禁止 → LIMIT 强制 → 敏感字段检测
- 安全检查失败 → 返回明确错误 + 审计记录，**绝不执行**

### 难点 4：智能体状态持久化与断点恢复

**问题：** 一次复杂分析可能涉及 10+ 轮 LLM 调用 + 多次数据检索，中途崩溃需要能从断点恢复而不是从头重跑。

**当前方案：**
- `AgentRuntime(ABC)` 定义统一的状态模型：`AgentState` → `AgentNode` → `Checkpoint`
- `CheckpointStore(ABC)` 抽象持久化接口 — 当前 `InMemoryCheckpointStore`（丢失即毁），目标 `SqliteCheckpointStore`（进程重启可恢复）+ `RedisCheckpointStore`（高性能）
- `WorkflowEngine(ABC)` 的 `start()` / `get_status()` 支持异步任务状态查询

### 难点 5：双架构共存下的工程治理

**问题：** Legacy AnalystAgent（Codex/GPT-5.5 时期遗留）和 Universal Orchestrator（新架构）共享底层 NLU、Text2SQL、ReportGenerator 组件，但编排逻辑完全独立 — 维护成本双倍，容易改一处影响另一处。

**当前方案：**
- **红线约束**：不修改 Legacy 路径代码，所有新功能在 Universal 路径新增
- **共享组件冻结**：NLU、Text2SQL、ReportGenerator 接口保持不变，只通过新增方法扩展
- **长期策略**：Legacy 路径在 Universal 路径稳定运行后逐步退役（时间表待定）

---

## 🏗 项目架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        🔵 前端 (React 19 + Vite)                            │
│  ┌──────────┐ ┌──────────┐ ┌───────────┐ ┌───────────┐ ┌───────────────┐  │
│  │  AIChat  │ │DataCenter│ │AnalyticsHub│ │AdminCenter│ │    设置中心    │  │
│  └────┬─────┘ └────┬─────┘ └─────┬─────┘ └─────┬─────┘ └───────┬───────┘  │
└───────┼────────────┼─────────────┼─────────────┼─────────────┼───────────┘
        │            │             │             │             │
   ┌────▼────────────▼─────────────▼─────────────▼─────────────▼──────┐
   │                     ⚡ FastAPI 网关                               │
   │  ┌─────────┐  ┌─────────┐  ┌──────────┐  ┌──────────────────┐  │
   │  │  认证   │  │  CORS   │  │  限流    │  │    可观测性      │  │
   │  │ (JWT)   │  │         │  │          │  │  (追踪 / 日志)   │  │
   │  └─────────┘  └─────────┘  └──────────┘  └──────────────────┘  │
   └──────────────────┬──────────────────────────────────────────────┘
                      │
       ┌──────────────┼──────────────┐
       │              │              │
  ┌────▼─────┐  ┌─────▼──────┐  ┌───▼──────────┐
  │ 经典     │  │  通用      │  │  评估         │
  │ Analyst  │  │ 编排器     │  │  与报告        │
  │ Agent    │  │  ⭐ 推荐   │  │               │
  └────┬─────┘  └─────┬──────┘  └───────────────┘
       │              │
       │    ┌─────────┼─────────┐
       │    │         │         │
  ┌────▼────▼──┐ ┌───▼────┐ ┌──▼──────────┐
  │  领域      │ │ 数据   │ │  分析        │
  │  路由器    │ │ 情报层 │ │  技能引擎    │
  │ (11 个领域) │ │        │ │              │
  └─────┬──────┘ └───┬────┘ └──────┬───────┘
        │            │             │
  ┌─────▼────────────▼─────┐ ┌─────▼──────────┐
  │     数据情报层         │ │   语义层        │
  │  ┌───────────────────┐ │ │ (YAML 指标)     │
  │  │   并行检索        │ │ └────────────────┘
  │  │  • SQL (DuckDB)   │ │
  │  │  • 向量 (Milvus)  │ │
  │  │  • 网络 (Tavily)  │ │
  │  │  • API 数据源     │ │
  │  └────────┬──────────┘ │
  │           │            │
  │  ┌────────▼──────────┐ │
  │  │    数据融合       │ │
  │  │  • 可信度评分     │ │
  │  │  • 新鲜度加权     │ │
  │  │  • 去重           │ │
  │  │  • 冲突检测       │ │
  │  └───────────────────┘ │
  └─────────────────────────┘
              │
    ┌─────────┼─────────┐
    │         │         │
┌───▼──┐ ┌───▼───┐ ┌───▼───┐
│DuckDB│ │Redis  │ │Milvus │
└──────┘ └───────┘ └───────┘
```

---

## 🔧 工程架构

### 分层设计

```
┌────────────────────────────────────────────────────────────┐
│  API 层 (api/v1/)                                          │
│  路由处理器 + 依赖注入 + 请求/响应 Schema (Pydantic)       │
├────────────────────────────────────────────────────────────┤
│  Service 层 (各模块 service.py)                             │
│  业务逻辑编排 — 接受 Store 实例 (DI)，不直接操作 DB        │
├────────────────────────────────────────────────────────────┤
│  Engine 层 (runtime / workflows / data_intelligence)       │
│  核心引擎 — AgentRuntime / WorkflowEngine / DataFusion     │
├────────────────────────────────────────────────────────────┤
│  Store 层 (各模块 store.py)                                 │
│  数据持久化 — SQLiteStore / RedisCache / MilvusVectorStore │
├────────────────────────────────────────────────────────────┤
│  Infrastructure 层                                          │
│  data_layer/ (DuckDB / PG / Redis) + vector_store/         │
└────────────────────────────────────────────────────────────┘
```

### 核心设计模式

| 模式 | 应用场景 | 示例 |
|---|---|---|
| **ABC + 多实现** | 所有可替换组件 | `CheckpointStore(ABC)` → `InMemory` / `Sqlite` / `Redis` |
| **依赖注入** | Service 获取 Store | `SomeService(store: SomeStore)` — FastAPI `Depends()` 装配 |
| **工厂模式** | 数据连接器注册 | `DataConnectorRegistry.register()` → `_placeholder_factory()` |
| **策略模式** | 领域路由、降级策略 | `DomainRouter.route()` / `FallbackStrategy` |
| **装饰器模式** | SQL 安全审计 | `SqlPlanAuditor.audit()` 包裹所有 SQL 执行路径 |
| **观察者模式** | 可观测性 Trace | `AgentTraceRecorder` → `RetrievalTraceRecorder` → `FusionTraceRecorder` |

### 数据流契约

每个模块内部遵循统一结构：

```
module_name/
├── __init__.py        # 公开导出（显式 __all__）
├── schemas.py         # Pydantic 模型 / frozen dataclass
├── service.py         # 业务逻辑（Service 类）
├── store.py           # 持久化（SQLite Store 类）
└── (可选) router stub # API 端点放在 api/v1/ 中
```

### 接口演化规则

| 规则 | 说明 |
|---|---|
| **ABC 签名冻结** | 所有 `@abstractmethod` 签名不可变 — 新方法通过新增 ABC 或新增具体方法添加 |
| **API Schema 只增不减** | Response 字段只新增不删除，字段类型不改变 |
| **新功能走新文件** | 不在已有类中大规模修改，通过新建类/文件叠加 |
| **配置统一入口** | 所有设置通过 `get_settings()` 获取，环境变量前缀 `DATAAGENT_`，业务代码零 `os.getenv()` |

### 数据库策略

```
开发/测试 → SQLite (零配置)
生产环境 → PostgreSQL (连接池 + Alembic 迁移)
OLAP 分析 → DuckDB (CSV/Parquet 直接挂载为虚拟表)
缓存/状态 → Redis (可选，不可用时降级到内存/SQLite)
向量检索 → Milvus (可选，不可用时降级到关键词匹配)
```

---

## 🔐 安全

| 层面 | 实现方式 |
|---|---|
| **身份认证** | JWT + 刷新令牌 |
| **权限控制** | 基于角色的访问控制（`RoleGate`） |
| **SQL 审计** | `SqlPlanAuditor` — 仅允许 SELECT、关键词拦截、LIMIT 上限、白名单校验 |
| **数据源 ACL** | 按用户隔离数据源访问权限 |
| **文件白名单** | CSV/Parquet 路径校验 |
| **审计日志** | 哈希链防篡改审计追踪 |
| **敏感数据** | PII 检测（密码、令牌、邮箱、电话、身份证号） |
| **密钥管理** | 所有密钥通过 `Settings` 类（pydantic-settings）管理，严禁硬编码 |

---

## 🧪 测试

```bash
# 后端测试（39 个测试模块，pytest）
cd backend
uv run pytest tests/ -v

# 运行指定测试
uv run pytest tests/test_data_intelligence.py -v
```

| 框架 | 范围 |
|---|---|
| PyTest | 后端单元测试 + API 测试 |
| FastAPI TestClient | 路由集成测试 |
| 评估系统 | 4 维度智能体评估（准确性、延迟、安全性、完整性） |

---

## 📐 设计原则

| 原则 | 执行方式 |
|---|---|
| **不删除已有有效代码** | `AnalystAgent`、`DataAnalysisWorkflow`、`DeterministicEmbeddingProvider` 均保留 |
| **保持接口兼容** | 所有 ABC 抽象方法签名冻结；API Schema 只增不减 |
| **避免大规模重构** | 不合并 `domain/` ↔ `domains/`、`data_analysis/` ↔ `analysis/` |
| **通过组合叠加新功能** | 新类实现已有 ABC；不对已有实现做侵入式修改 |
| **配置驱动** | 所有配置通过 `Settings` 类管理；环境变量前缀 `DATAAGENT_`；业务代码禁止 `os.getenv()` |
| **诚实降级** | 数据不可用时明确报错，绝不生成假数据 |

---

## 🤝 参与贡献

本项目遵循严格的开发规范。在贡献代码之前，请先阅读：

1. **[`CLAUDE.md`](CLAUDE.md)** — 完整开发规范
2. **[`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md)** — 五阶段开发路线图
3. **[`PROJECT_HANDOVER_REPORT.md`](PROJECT_HANDOVER_REPORT.md)** — 基线文档

**提交规则：**
- 新功能必须包含测试（最低要求：正常路径 + 主要错误路径）
- 提交前 `uv run pytest` 必须全部通过
- 禁止提交 `.env` 文件
- API Schema 只能新增字段 — 禁止删除字段或修改字段类型

---

<div align="center">

<br />

**UDIA** — *让自然语言驱动数据决策。*

<br />

<img src="https://img.shields.io/badge/Python-FFD43B?style=flat-square&logo=python&logoColor=blue" />
<img src="https://img.shields.io/badge/TypeScript-007ACC?style=flat-square&logo=typescript&logoColor=white" />
<img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" />
<img src="https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB" />
<img src="https://img.shields.io/badge/Duckdb-000000?style=flat-square&logo=Duckdb&logoColor=yellow" />
<img src="https://img.shields.io/badge/PostgreSQL-316192?style=flat-square&logo=postgresql&logoColor=white" />
<img src="https://img.shields.io/badge/redis-%23DD0031.svg?&style=flat-square&logo=redis&logoColor=white" />
<img src="https://img.shields.io/badge/Milvus-00A1EA?style=flat-square&logo=milvus&logoColor=white" />

<br />
<br />

<sub>由 DataAgent 团队用 ❤️ 构建 | © 2026</sub>

</div>
