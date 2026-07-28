# DataAgent — 企业级工程审查报告

**审查日期：** 2026-07-27
**审查范围：** 全项目（232 Python 后端文件 + 42 TypeScript 前端文件）
**代码规模：** 后端 13,310 行 + 前端 7,299 行 = 20,609 行
**测试：** 188 个测试，100% 通过

---

## 一、项目概览

| 指标 | 数值 |
|------|------|
| 项目名 | DataAgent — Universal Data Analyst Agent |
| 定位 | 企业级自然语言数据分析智能体 |
| 设计目标 | Agent + Harness + Workflow + Durable + Loop |
| 后端语言 | Python 3.14 |
| 后端框架 | FastAPI + pydantic-settings |
| 前端 | React 19 + TypeScript 5.8 + Vite 6 + Tailwind CSS 4 |
| 数据库 | SQLite（本地）+ DuckDB（OLAP）+ PostgreSQL（预留）+ Redis（预留） |
| 向量存储 | Milvus |
| LLM Provider | DeepSeek / Groq / Qwen / GLM（4 个 Provider） |
| 后端子系统 | 36 个 Python 包 |
| API 端点 | 50+ 个（18 个路由组） |
| External Provider | 18 个外部 API（7 个领域） |
| 测试文件 | 47 个测试文件，188 个用例 |

---

## 二、当前架构分析

### 2.1 总体架构图

```
┌──────────────────────────────────────────────────────────────────┐
│                         前端 (React SPA)                         │
│  12 页面 | AuthProvider | apiClient (JWT auto-inject+refresh)    │
└──────────────────────────────┬───────────────────────────────────┘
                               │ HTTP/SSE
┌──────────────────────────────▼───────────────────────────────────┐
│                      FastAPI Backend                              │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    API Layer (18 route groups)               │ │
│  │  router.py → agent | chat | datasources | universal_analysis │ │
│  │             | data_intelligence | rag | models | domains ... │ │
│  └───────┬──────────────┬──────────────┬───────────────────────┘ │
│          │              │              │                          │
│  ┌───────▼──────┐ ┌─────▼──────┐ ┌────▼──────────────┐          │
│  │ Legacy Path  │ │Universal   │ │Data Intelligence  │          │
│  │ (Path A)     │ │Path (B)    │ │Path (C)           │          │
│  │ AnalystAgent │ │Orchestrator│ │RetrievalRouter    │          │
│  │ → SQLAgent   │ │→ DomainRtr │ │→ DataFusionEngine │          │
│  │ → PythonTool │ │→ Connector │ │→ FallbackStrategy │          │
│  │ → ChartTool  │ │→ SkillEngn │ │                    │          │
│  │ → ReportAgent│ │→ ChartTool │ │                    │          │
│  └───────┬──────┘ └─────┬──────┘ └────────┬──────────┘          │
│          │              │                 │                       │
│  ┌───────▼──────────────▼─────────────────▼───────────────────┐ │
│  │                     Data Layer                              │ │
│  │  SQLite Stores (10) | DuckDB OLAP | Redis | PostgreSQL     │ │
│  │  Data Connectors (9 types) | Semantic Layer | RAG Pipeline │ │
│  │  External Providers (18 APIs) | Milvus Vector Store        │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                  Agent Runtime Framework (ABC — UNUSED)     │ │
│  │  LangGraphAgentRuntime | AgentNode | Checkpoint | Harness  │ │
│  │  PlannerNode | ExecutorNode | ReflectionNode               │ │
│  └─────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

### 2.2 三条执行路径

项目存在三条并行的分析执行路径：

| 维度 | Path A (Legacy) | Path B (Universal) | Path C (AgentRuntime) |
|------|----------------|-------------------|----------------------|
| **入口** | POST /agent/tasks | POST /universal-analysis/run | 无 API 端点 |
| **编排器** | AgentTaskService → AnalystAgent | UniversalAnalysisOrchestrator | LangGraphAgentRuntime |
| **领域路由** | DataDomain 枚举 | DomainRouter (YAML) | 不适用 |
| **数据检索** | 单数据源 SQL | 多级并行检索 + 外部 API | 不适用 |
| **状态** | **生产使用** | **生产使用** | **仅测试中使用** |
| **检查点** | 无 | 无 | 有（但未接入生产） |
| **重试** | 无 | 无 | 有（但未接入生产） |

**关键发现：AgentRuntime 框架（Path C）是一个设计良好但完全未使用的抽象层。** `LangGraphAgentRuntime`、`AgentNode`、`AgentPhase`、Checkpoint/Retry 系统在测试中存在，但在生产代码中从未被实例化或调用。

### 2.3 模块依赖关系

**最被依赖的模块（高 Fan-In）：**

| 模块 | 被依赖次数 | 风险 |
|------|-----------|------|
| `core/config.py` (Settings) | 20 | 全局配置单例，耦合合理 |
| `auth/schemas.py` (UserRead) | 18 | 认证类型，耦合合理 |
| `api/v1/auth.py` (get_current_user) | 18 | 认证依赖，不可避免 |
| `data_analysis/schema.py` | 15 | Schema 类型作为数据契约 — 合理 |
| `data_analysis/domains.py` (DataDomain) | 11 | 领域枚举，耦合合理 |

**最耦合的文件（高 Fan-Out）：**

| 文件 | 内部导入数 | 风险等级 |
|------|-----------|---------|
| `api/v1/universal_analysis.py` | **21** | 🔴 Critical — God Object 反模式 |
| `agent_tasks/service.py` | 14 | 🟡 High — 承担了编排器职责 |
| `agents/analyst_agent.py` | 10 | 🟡 Medium — Agent 编排器 |
| `universal_analysis/orchestrator.py` | 12 | 🟡 Medium — 编排器 |

### 2.4 模块职责矩阵

| 子系统 | 完成度 | 独立性 | 问题 |
|--------|--------|--------|------|
| `data_analysis/` | 80% | ✅ 完全自包含 | 12 个文件形成内聚集群 |
| `analysis/` | 70% | ✅ 完全自包含 | 6 种分析技能 |
| `models/` | 45% | ✅ 自包含 | Gateway ABC 无生产实现 |
| `embeddings/` | 25% | ✅ 自包含 | **仅 SHA256 伪嵌入，无语义** |
| `vector_store/` | 40% | ✅ 自包含 | Milvus 接口可用 |
| `domain/` | 80% | ✅ 自包含 | YAML 配置驱动 |
| `security/` | 60% | ⚠️ 3/4 模块是死代码 | ACL/Whitelist/AuditLog 从未导入 |
| `api/v1/` | 85% | ❌ 高度耦合 | 路由直接连线所有子系统 |
| `runtime/` | 35% | ❌ 未使用 | AgentRuntime ABC + LangGraphAgentRuntime 仅测试 |
| `workflows/` | 10% | ❌ 未使用 | WorkflowEngine ABC 零实现 |

---

## 三、核心业务流程

### 3.1 Agent 执行流程（Path A — 生产使用）

```
HTTP POST /api/v1/agent/tasks
  │
  ▼
AgentTaskService.create_task()                ← 同步执行，无后台队列
  │
  ├─ [无 datasource_id] → FAILED
  │
  └─ [有 datasource_id] → _run_analysis_task()
       │
       ├─ record_event(QUEUED → THINKING → ... → REPORT_GENERATING)  ← SSE 事件（一次性写入）
       │
       └─ AnalystAgent.analyze()               ← 单体调用，无内部 try/except
            │
            ├─ NLU.parse()                     → QueryIntent
            ├─ SQLAgent.inspect_schema()       → DataSourceSchema
            ├─ SQLAgent.generate_sql()         → SQLPlan
            ├─ SQLAgent.execute(sql_plan)      → SQLAgentResult
            ├─ PythonAnalysisTool.analyze()    → AnalysisSummary
            ├─ ChartTool.generate()            → ChartSpec
            └─ ReportAgent.generate()          → AnalysisReport
```

**问题：**
- AgentTask 在 HTTP 请求线程内同步执行 — 无后台 Worker，无任务队列
- SSE 不是真正的流式传输 — 所有事件在执行完成后一次性回放
- `AnalystAgent.analyze()` 无 try/except — 任何步骤失败会丢失之前所有结果

### 3.2 数据检索流程（Path B — 生产使用）

```
用户问题
  │
  ▼
DataAcquisitionPlanner.plan()                  ← 分析问题，规划数据需求
  │
  ▼
DataSourceRegistry.list_candidates()           ← 收集所有可用候选数据源
  │
  ├─ Level 1: 企业数据源 (datasource_records)
  ├─ Level 2: 领域 API (ExternalProviderRegistry)
  ├─ Level 3: Web Search (online_search_config)
  └─ Level 4: RAG/Milvus (rag_config)
  │
  ▼
RetrievalRouter.retrieve()
  │
  └─ asyncio.gather() ─── 并行执行 ───┐
       │         │         │          │
       L1        L2        L3         L4
       DB    HTTP APIs  WebSearch   Milvus
       │         │         │          │
       └────┬────┴────┬────┴────┬─────┘
            │         │         │
            ▼         ▼         ▼
       DataValidator.is_valid()
            │
            ▼
       [无数据] → FallbackStrategy (不生成假数据)
       [有数据] → DataFusionEngine.fuse()
                    ├─ _score_credibility()    ← 基于 source_type 标签，非实际数据质量
                    ├─ _score_freshness()      ← 基于 source_type 标签，非实际时间戳
                    ├─ _deduplicate()          ← 仅 URL 去重，无内容去重
                    ├─ _detect_conflicts()     ← 情感极性启发式，上限 10 个
                    └─ 复合置信度计算
```

### 3.3 RAG 文档流

```
MD 文档上传
  │
  ▼
RagDocumentScanner → MarkdownDocumentParser → MarkdownTextChunker
  │                    (仅 MD 格式)            (chunk_size=1200, overlap=150)
  ▼
DeterministicEmbeddingProvider                ← ⚠️ SHA256 伪嵌入，非语义嵌入
  │
  ▼
MilvusVectorStore.insert()                    ← HNSW + COSINE
  │
  ▼
RagSearchService.search()
  │
  ├─ DeterministicEmbeddingProvider.embed_texts(query)
  └─ MilvusVectorStore.search()               ← 基于 SHA256 hash 空间距离
```
**关键问题：RAG 使用 SHA256 确定性嵌入，语义搜索功能实质不可用。**

### 3.4 API 调用链路

```
前端 (React SPA)
  │
  ├─ apiClient.ts (JWT Bearer 注入 + 401 自动 refresh)
  │
  ▼
FastAPI Backend
  │
  ├─ CORS 中间件 (allow_origins=localhost:3000, allow_credentials=True)
  ├─ get_current_user (JWT 解码 + 用户验证)
  │
  ▼
路由处理器
  │
  ├─ 统一模式: Depends(get_current_user) + Depends(get_*_service)
  ├─ 不一致: 部分端点使用 Pydantic response_model，部分使用 dict
  │
  ▼
Service 层
  │
  ├─ AgentTaskService → AnalystAgent (Legacy)
  ├─ DataIntelligenceService → RetrievalRouter (Universal)
  ├─ DataSourceService → SQLiteDataSourceStore
  └─ AuthService → SQLite (user/refresh_token)
```

---

## 四、架构风险评估

### 🔴 Critical

| ID | 风险 | 影响 | 根因 |
|----|------|------|------|
| **C1** | **RAG 语义搜索不可用** | 所有 RAG 查询返回随机结果 | `DeterministicEmbeddingProvider` 使用 SHA256 伪嵌入 |
| **C2** | **AgentRuntime 框架完全未使用** | 无检查点、无重试、无状态恢复 | `LangGraphAgentRuntime` 仅测试中存在，生产路径绕过了它 |
| **C3** | **API 密钥明文存储在 .env** | 凭据泄露可造成财务损失 | 16+ 个真实 API 密钥在 `.env` 文件中 |
| **C4** | **自定义 JWT 实现** | 令牌安全漏洞 | 未审计的 hand-rolled JWT，忽略 `alg` header 验证 |

### 🟡 High

| ID | 风险 | 影响 | 根因 |
|----|------|------|------|
| **H1** | **无速率限制** | Brute-force 攻击 Login/Register | 全局缺少速率限制中间件 |
| **H2** | **三条并行执行路径** | 维护成本 3 倍，功能分裂 | Legacy + Universal + AgentRuntime 三套架构 |
| **H3** | **SSE 非实时** | 用户体验假流式 | 所有事件执行完毕后才一次性回放 |
| **H4** | **10 个独立 SQLite Store 无共享基类** | 代码重复、连接泄漏风险 | 无 `BaseSQLiteStore` 抽象 |
| **H5** | **Token 存 localStorage** | XSS 攻击可窃取令牌 | 前端 token 存储策略 |
| **H6** | **`_mock_response` 在生产代码** | 调试后门可被利用 | universal_analysis.py / data_intelligence.py |
| **H7** | **universal_analysis.py 21 个内部导入** | God Object 反模式 | 路由文件直接连线所有基础设施 |

### 🟠 Medium

| ID | 风险 | 影响 | 根因 |
|----|------|------|------|
| **M1** | `app.domain` vs `app.domains` 命名冲突 | 开发者混淆 | 两套独立的"领域"系统 |
| **M2** | 数据新鲜度评分纯标签化 | 3 天前的天气数据评分 0.95 | 不检查实际时间戳 |
| **M3** | 内容去重缺失 | 不同 URL 的相同内容不会被合并 | 仅 URL 去重 |
| **M4** | 无并发控制 | 20 个外部 API 同时调用无上限 | asyncio.gather 无信号量 |
| **M5** | 安全模块是死代码 | ACL/Whitelist/AuditLog 从未被调用 | 三个模块零消费者 |
| **M6** | API 响应格式不一致 | Pydantic 模型与 raw dict 混用 | 缺少统一 envelope |

### 🟢 Low

| ID | 风险 | 影响 | 根因 |
|----|------|------|------|
| **L1** | `checkpoint` 最终失败时丢失持久化 | 重试耗尽后的 FAILED 状态不保存 | `_run_node_with_retry` 的 bug |
| **L2** | 无 Account Lockout | 可无限尝试登录 | 缺少失败计数 |
| **L3** | 模型网关无熔断器 | 宕机的 Provider 每次请求仍尝试 | 无 Circuit Breaker 模式 |
| **L4** | DataDomain 枚举与 DomainConfig YAML 不同步 | 新领域需同时更新两处 | 枚举硬编码 vs YAML 配置 |

---

## 五、子系统完成度评估

| 子系统 | 完成度 | 评估 |
|--------|--------|------|
| FastAPI 路由层 | 90% | 18 个路由组全部注册 |
| Agent 运行时 (ABC) | 25% | 设计良好但未接入生产 |
| Workflow 引擎 | 10% | 仅有 ABC，零实现 |
| 模型网关 | 35% | ABC 就绪，具体实现不完整 |
| 工具系统 | 70% | SQL/Python/Chart 可用 |
| 数据层 | 55% | SQLite 完善，PostgreSQL/Redis 预留 |
| 数据连接器 | 60% | 9 种类型，6 种占位符 |
| 语义层 | 80% | YAML 加载 + 4 领域完整 |
| 领域插件 | 30% | 仅 4/11 YAML active |
| 数据情报层 | 70% | 5 级检索可用，融合评分已实现 |
| 通用分析编排器 | 65% | 核心链路完整 |
| 评估系统 | 55% | API 就绪，Dashboard 待实现 |
| 可观测性 | 30% | 内存 Trace，新增 Retrieval/Fusion/RAG Trace |
| RAG 系统 | 30% | **管道可用但嵌入层无效** |
| 向量存储 | 40% | Milvus 接口完整 |
| 前端页面 | 70% | 12 页可用，V1 死代码已清理 |
| 安全模块 | 45% | SQL 审计坚实，ACL/Whitelist/Audit 未接入 |
| External Provider | 85% | 18 个 API 配置完整，领域路由正常 |
| Redis | 15% | Cache 类就绪，仅 DataIntelligenceService 注入 |
| 测试套件 | 188 测试 | 100% 通过 |

---

## 六、技术债务清单

| ID | 债务 | 偿还成本 | 影响范围 |
|----|------|---------|---------|
| D-01 | Legacy + Universal + AgentRuntime 三架构并存 | 高（需统一编排器） | 功能分裂 |
| D-02 | AgentRuntime / WorkflowEngine 无生产实现 | 高（核心基础设施） | 无持久化工作流 |
| D-03 | SHA256 伪嵌入 | 中（切换 BGE + 重建索引） | RAG 搜索无意义 |
| D-04 | 10 个独立 SQLite Store | 中（提取 BaseSQLiteStore） | 代码重复 |
| D-05 | universal_analysis.py God Object | 中（提取 Service Facade） | 可维护性 |
| D-06 | 自定义 JWT | 低（切换 python-jose） | 安全性 |
| D-07 | 无速率限制 | 低（添加 slowapi） | 安全性 |
| D-08 | SSE 假流式 | 中（改为真正异步事件推送） | 用户体验 |
| D-09 | `app.domain` vs `app.domains` | 中（重命名统一） | 可维护性 |
| D-10 | 安全模块未接入 | 低（写入依赖注入） | 安全边界 |

---

## 七、数据流完整性检查

| 检查项 | 状态 | 备注 |
|--------|------|------|
| 数据源 → 检索 → 分析 | ✅ | 5 级检索完整 |
| 多级检索并行执行 | ✅ | asyncio.gather |
| 数据融合 | ✅ | DataFusionEngine 已升级 |
| 无数据时明确拒绝 | ✅ | FallbackStrategy 不生成假数据 |
| RAG 文档 → Embedding → 检索 | ⚠️ | 嵌入层非语义（SHA256） |
| 外部 Provider 领域路由 | ✅ | 18 个 API × 7 领域 |
| SSE 事件推送 | ⚠️ | 假流式（一次性回放） |
| Agent 状态持久化 | ❌ | Checkpoint 系统未接入生产 |

---

*本报告基于 2026-07-27 完整代码扫描 + 4 个并行分析 Agent + 188 个测试结果生成。*
