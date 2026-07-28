# DataAgent 接管后开发路线图

**基线：** PROJECT_HANDOVER_REPORT.md（2026-07-27）
**原则：** 不重新设计架构、保持接口兼容、优先完成未实现功能、不删除已有有效代码、避免大规模重构

---

## 一、架构约束（红线）

以下已有模块**保持不动**，后续开发在其**既有接口**之上叠加实现：

| 保留模块 | 当前形态 | 开发策略 |
|---|---|---|
| **Agent Runtime** (`runtime/`) | `AgentRuntime(ABC)` + `AgentState` + `AgentNode(ABC)` + `LangGraphAgentRuntime` | 补齐 `LangGraphAgentRuntime` 的持久化 Checkpoint，不改 ABC 签名 |
| **Workflow** (`workflows/`) | `WorkflowEngine(ABC)` + `DataAnalysisWorkflow` | 保持 `DataAnalysisWorkflow` 不变；新增实现 `WorkflowEngine` 的具体类 |
| **Semantic Layer** (`semantic/`) | YAML → `SemanticLayer` → `context_for_domain()` | 保持接口；仅新增更多领域的 YAML 文件 |
| **Data Layer** (`data_layer/`) | `PostgreSQLConnectionManager` + `DuckDBOlapEngine` + `RedisCache` + `SchemaParser` | 保持现有类不变；补齐 PostgreSQL 连接池、Redis 实际接入 |
| **RAG** (`rag/`) | `RagSearchService` + `EmbeddingPipeline` + `DeterministicEmbeddingProvider` | 保持 `EmbeddingProvider` ABC 不变；新增 `BGEProvider` 实现 |
| **权限体系** (`auth/`) | JWT + `AuthService` + `get_current_user` + `RoleGate` | **完全不动** |

---

## 二、总体路线（5 个阶段，10 周）

```
阶段 1（第 1-2 周）       阶段 2（第 3-4 周）       阶段 3（第 5-6 周）
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│ 代码清理 + 死代码 │ ──→ │ 数据链路补齐     │ ──→ │ 运行时落地       │
│ 重复函数提取      │      │ DataAsset→DuckDB │      │ WorkflowEngine   │
│ mock后门守卫      │      │ DataFusion评分   │      │ Checkpoint持久化 │
│ 测试统一pytest   │      │ Hybrid Retrieval │      │ Redis接入        │
└─────────────────┘      └─────────────────┘      └─────────────────┘

阶段 4（第 7-8 周）       阶段 5（第 9-10 周）
┌─────────────────┐      ┌─────────────────┐
│ 生产化加固       │ ──→ │ 产品收尾         │
│ BGE Embedding   │      │ 前端乱码+可视化  │
│ Milvus运维       │      │ Evaluation API   │
│ PostgreSQL升级   │      │ Report导出       │
│ Security加固     │      │ Multi-Domain填充 │
└─────────────────┘      └─────────────────┘
```

---

## 三、阶段 1：清理与稳定（第 1-2 周）

**目标：消除已知技术债务，不引入行为变更。**

### 1.1 AIChat 死代码移除

| 项 | 说明 |
|---|---|
| **文件** | `frontend/pages/AIChat.tsx` |
| **操作** | 删除 `buildUniversalReportMarkdown()`（第 141-213 行），该函数已不被任何调用方使用 |
| **验证** | `grep -r "buildUniversalReportMarkdown[^V]" frontend/` 确认零引用后删除 |
| **接口影响** | 无 — V2 已在所有调用点使用，行为不变 |

### 1.2 重复函数提取

| 项 | 说明 |
|---|---|
| **问题** | `_legacy_data_domain()` 在 `universal_analysis/orchestrator.py:132` 和 `api/v1/universal_analysis.py:452` 完全重复 |
| **操作** | 保留一份在 `app/domain/mapping.py`（新建），两处改为 import；函数签名和行为完全不变 |
| **接口影响** | 无 — 纯内部重构 |

### 1.3 Mock Transport 环境守卫

| 项 | 说明 |
|---|---|
| **问题** | `_mock_response` 在 3 个生产代码路径中无守卫可用 |
| **操作** | 在 `Settings` 中添加 `allow_mock_transport: bool = False`，3 处 `_mock_response` 处理逻辑外包到 `if settings.allow_mock_transport` 守卫内；生产环境默认为 `False` |
| **涉及文件** | `api/v1/universal_analysis.py`、`api/v1/data_intelligence.py`、`online_search/service.py` |
| **接口影响** | 无 — 生产环境行为完全不变（`allow_mock_transport` 默认 False） |

### 1.4 连接器闭包修复

| 项 | 说明 |
|---|---|
| **问题** | `data/connectors/registry.py:30-37` 的 lambda 闭包依赖默认参数 `connector_type=connector_type` |
| **操作** | 将循环体改为 `for connector_type in [...]` 内部调用独立工厂函数 `_placeholder_factory(connector_type)`，消除闭包陷阱 |
| **接口影响** | 无 — `DataConnectorRegistry.register()` 签名不变 |

### 1.5 测试风格统一

| 项 | 说明 |
|---|---|
| **问题** | `test_runtime_contracts.py` 使用 `unittest.TestCase`，其余 38 个测试用 pytest |
| **操作** | 将 `test_runtime_contracts.py` 改为纯 pytest 风格（`def test_...` + `pytest.raises`），不改变测试断言逻辑 |
| **接口影响** | 无 — 仅测试文件 |

---

## 四、阶段 2：数据链路补齐（第 3-4 周）

**目标：打通 DataAsset → DuckDB 可执行查询 + Data Fusion 证据评分 + AIChat Hybrid Retrieval 可视化。**

### 2.1 DataAsset → DuckDB 可执行查询链（P0 #5 + P1 #6）

```
当前：DataAsset 注册 → CSV 文件元数据 → FileConnector 仅返回文件信息（不执行 SQL）
目标：DataAsset 注册 → CSV 文件 → DuckDB 自动建视图 → 可 SELECT 查询
```

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `data_assets/service.py` | 新增 `execute_query(dataset_id, sql)` 方法，调用 DuckDB |
| ② | `data/connectors/file.py` | 在 `FileConnector.retrieve()` 中为 CSV 文件走 DuckDB 路径：`attach_csv → SELECT` |
| ③ | `data_layer/duckdb_engine.py` | 新增 `attach_csv(view_name, csv_path)` 方法（与已有 `attach_parquet` 对称） |
| ④ | `api/v1/data_assets.py` | 新增 `POST /data-assets/{id}/query` 端点 |

**接口兼容：**
- `FileConnector.retrieve()` 签名不变，仅补充 CSV 分支的实现逻辑（替换当前的元数据-only 返回）
- `DuckDBOlapEngine` 保持已有方法不变，新增方法

### 2.2 Data Fusion 证据评分（P0 #3）

```
当前：DataFusionEngine.fuse() — 简单 concat + 线性算分
目标：可信度评分 + 新鲜度评分 + 来源去重 + 冲突检测
```

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `data_intelligence/schemas.py` | 新增 `SourceCredibility`、`SourceFreshness`、`FusionConflict` 数据类 |
| ② | `data_intelligence/fusion.py` | 在 `DataFusionEngine` 中新增 `_score_credibility()`、`_score_freshness()`、`_deduplicate()`、`_detect_conflicts()` 方法 |
| ③ | `data_intelligence/fusion.py` | 修改 `fuse()` 方法：在 `pd.concat` 之后依次调用上述评分/去重/冲突检测 |
| ④ | `api/v1/universal_analysis.py` | 响应中新增 `credibility_scores`、`freshness_scores`、`conflicts` 字段 |

**接口兼容：**
- `DataFusionEngine.fuse()` 返回类型 `FusedDataset` 保持不变（已有 `sources`、`citations`、`confidence` 字段足够承载新信息）
- 新增字段通过 `sources` 列表中的 `credibility`/`freshness` 子字段传递

### 2.3 AIChat 接入 Hybrid Retrieval 可视化（P0 #4）

```
当前：AIChat Universal Workflow 模式 → 单数据源 SQL → 报告
目标：Universal Workflow 模式 → Hybrid Retrieval 进度可见 → 多源融合报告
```

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `api/v1/universal_analysis.py` | `run_universal_analysis()` 在有 DataSource 时也尝试调用 `DataIntelligenceService`（当前仅在 online_search 模式下调用） |
| ② | `api/v1/universal_analysis.py` | 新增 `POST /universal-analysis/run/stream` SSE 端点，逐事件推送检索进度 |
| ③ | `frontend/pages/AIChat.tsx` | 新增"检索进度"面板：展示 Retrieval Level、Source、Row Count、Status |
| ④ | `frontend/api/universalAnalysisApi.ts` | 新增 `runStream()` 方法解析 SSE 事件 |

**接口兼容：**
- 已有 `POST /universal-analysis/run` 端点行为不变
- 新增 SSE 端点为独立端点，不破坏现有调用
- 前端只在 `analysisMode === 'universal_workflow'` 时展示新面板

---

## 五、阶段 3：运行时落地（第 5-6 周）

**目标：补齐 AgentRuntime 和 WorkflowEngine 的具体实现。**

### 3.1 WorkflowEngine 具体实现

```
当前：WorkflowEngine(ABC) — 零实现
目标：DurableWorkflowEngine — 可启动、可查询状态、可恢复
```

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `workflows/engine.py` | 保持 `WorkflowEngine(ABC)` 不变 |
| ② | `workflows/durable_engine.py`（新建） | 新建 `DurableWorkflowEngine(WorkflowEngine)`：实现 `start()`、`get_status()` |
| ③ | `workflows/durable_engine.py` | `start()` 将 WorkflowRun 写入 SQLite，使用 `asyncio.create_task` 后台执行 |
| ④ | `workflows/durable_engine.py` | `get_status()` 从 SQLite 读取状态返回 |

**接口兼容：**
- `WorkflowEngine(ABC)` 的 `start()` 和 `get_status()` 签名不变
- `DataAnalysisWorkflow` 保持不变，`DurableWorkflowEngine` 是新增的具体类
- 已有的 `agent_tasks/service.py` 不强制迁移，新 Engine 可独立使用

### 3.2 Checkpoint 持久化

```
当前：InMemoryCheckpointStore — 进程重启即丢失
目标：SqliteCheckpointStore — 持久化，支持 Resume
```

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `runtime/checkpoint.py` | 保持 `CheckpointStore(ABC)` 不变 |
| ② | `runtime/checkpoint.py` | 新增 `SqliteCheckpointStore(CheckpointStore)` 实现 `save()` 和 `latest()` |
| ③ | `runtime/graph_runtime.py` | `LangGraphAgentRuntime` 构造器已支持传入 `checkpoint_store`，无需改签名；只需在 AgentTaskService 调用时传入 `SqliteCheckpointStore` 替代 `InMemoryCheckpointStore` |

**接口兼容：**
- `CheckpointStore(ABC)` 不变
- `LangGraphAgentRuntime.__init__()` 参数列表不变
- 仅调用方替换注入的 store 类型

### 3.3 Redis 正式接入

```
当前：RedisCache — 有接口，无实际调用方
目标：SSE 消息缓存 + Agent 状态缓存 + Session 短期记忆
```

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `data_layer/redis_cache.py` | 保持 `RedisCache` 类不变，已有 set/get/delete/TTL 方法完整 |
| ② | `api/v1/agent.py` | SSE 事件流中写入 Redis 缓存（`agent:sse:{task_id}`） |
| ③ | `agent_tasks/service.py` | Agent 执行状态写入 Redis（`agent:state:{task_id}`） |
| ④ | `chat_sessions/service.py` | Session 上下文写入 Redis（`session:context:{session_id}`，TTL 30min） |

**接口兼容：**
- `RedisCache` 类零改动
- 各 Service 类内部新增 Redis 调用，不改变公开方法签名

---

## 六、阶段 4：生产化加固（第 7-8 周）

**目标：替换假嵌入、Milvus 运维、PostgreSQL 升级、安全加固。**

### 4.1 BGE Embedding Provider

```
当前：DeterministicEmbeddingProvider（SHA256 伪向量）
目标：BGEProvider（BAAI/bge-large-zh-v1.5），保持 EmbeddingProvider ABC 不变
```

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `embeddings/provider.py` | 保持 `DeterministicEmbeddingProvider` 不动（保留用于 CI/测试） |
| ② | `embeddings/bge_provider.py`（新建） | 新建 `BGEProvider(EmbeddingProvider)`，通过 `FlagEmbedding` 或 `sentence-transformers` 加载 BGE 模型 |
| ③ | `core/config.py` | 新增 `embedding_provider: str = "deterministic"` 配置项，可选值 `"deterministic"` / `"bge"` |
| ④ | `rag/search_service.py` | 根据配置选择 `DeterministicEmbeddingProvider` 或 `BGEProvider`，`RagSearchService` 签名不变 |

**接口兼容：**
- `EmbeddingProvider(ABC)` 的 `embed_texts()` 签名不变
- `RagSearchService.__init__()` 参数不变（接受 `EmbeddingProvider` 抽象）

### 4.2 PostgreSQL Repository 抽象

```
当前：各模块直连 SQLite（无抽象层）
目标：Repository ABC → SQLite 实现 + PostgreSQL 实现（通过 Alembic）
```

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | 保持所有已有 SQLite Store 类不变（`auth/repository.py`、`memory/sqlite_store.py`、`security/sql.py` 等） |
| ② | `data_layer/repository.py`（新建） | 定义通用 `Repository[T]` 抽象基类 |
| ③ | `data_layer/postgresql_pool.py`（新建） | `PostgreSQLConnectionPool` 基于 `asyncpg` 或 `psycopg_pool` |
| ④ | 各模块新增 `*_pg.py` | 逐步为 auth、memory、chat_sessions 新增 PostgreSQL 实现 |
| ⑤ | 引入 Alembic | `backend/alembic/` + 初始 migration |

**接口兼容：**
- 已有 SQLite 路径**完全不动**，作为默认本地开发方案
- 新增 PostgreSQL 路径仅在 `environment=production` 时激活

### 4.3 Security 加固

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `security/sql.py` | 保持 `SqlPlanAuditor` 不变 |
| ② | `security/data_source_acl.py`（新建） | 数据源级权限隔离：用户只能查询自己注册的 DataSource |
| ③ | `security/file_whitelist.py`（新建） | CSV/Parquet 文件路径白名单校验 |
| ④ | `security/audit_log.py`（新建） | 审计日志哈希链，防篡改 |

### 4.4 Milvus 生产运维

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `vector_store/milvus_store.py` | 保持 `MilvusVectorStore` 不变 |
| ② | `vector_store/collection_manager.py`（新建） | `ensure_collection()`、`check_index()`、`rebuild_index()` |
| ③ | `api/v1/vector_store.py` | 新增 `POST /collections/{name}/reindex`、`GET /collections/{name}/status` |
| ④ | `rag/import_service.py` | 新增批量导入任务 + 失败重试逻辑 |

---

## 七、阶段 5：产品收尾（第 9-10 周）

**目标：前端打磨 + 评估产品化 + 报告导出 + 多领域填充。**

### 5.1 前端产品收尾（P0 #1 + P2 #16）

| 页面 | 操作 |
|---|---|
| **AIChat** | 清理逻辑在阶段 1 已完成；阶段 5 新增检索进度可视化（已在 2.3 完成）；新增引用来源面板 |
| **DataCenter** | 全面审查中文编码路径，确保 `ensure_ascii=False` 在前后端一致 |
| **报告中心 (AnalyticsHub)** | 报告版本列表 + 差异对比视图 |
| **AdminCenter** | "计划中" Tab 改为展示 RAG/DataAsset/Retrieval 实时状态 |
| **Settings** | 统一模型配置和检索配置到一个页面 |

### 5.2 Evaluation API + Dashboard（P1 #9）

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `api/v1/evaluation.py`（新建） | `POST /evaluation/runs` — 提交评估任务；`GET /evaluation/runs/{id}` — 获取评分结果 |
| ② | `evaluation/evaluator.py` | 保持 `AgentEvaluator` 接口不变；新增 `evaluate_from_task(task_id)` 方法 |
| ③ | `evaluation/test_cases/` | 新增 5-8 个多领域测试用例 |
| ④ | `frontend/pages/AdminCenter.tsx` | 新增 "Evaluation" Tab，展示评分趋势图 |

### 5.3 Universal Report 导出（P1 #8）

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `reports/service.py` | 新增 `export_pdf(report_id)` / `export_html(report_id)` 方法 |
| ② | `api/v1/reports.py` | 已有 `GET /reports/{id}/export`（Markdown）；新增 `?format=pdf` / `?format=html` 查询参数 |
| ③ | `frontend/pages/AnalyticsHub.tsx` | 新增 PDF / HTML / Markdown 导出按钮 |

### 5.4 Semantic Layer 多领域填充（P1 #7）

```
当前：仅 enterprise YAML 完整
目标：至少完成 finance + game + entertainment 三个领域的 YAML
```

| 领域 | 操作 |
|---|---|
| **finance** | `domain/configs/finance.yaml` (`status: placeholder` → `active`) + `semantic/finance_metrics.yaml`（股票/基金/指数指标） |
| **game** | `domain/configs/gaming.yaml` (`status: placeholder` → `active`) + `semantic/game_metrics.yaml`（DAU/留存/付费指标） |
| **entertainment** | `domain/configs/entertainment.yaml` (`status: placeholder` → `active`) + `semantic/entertainment_metrics.yaml`（热度/舆情/榜单指标） |

> 注意：领域 Plugin 仍保持 `FutureDomainPlugin`（阶段 5 不实现自定义 Plugin），仅通过 YAML 配置驱动。这样 `DomainRouter.route()` 和 `SemanticLayer.context_for_domain()` 可以直接工作，无需写 Python 代码。

### 5.5 Observability 全链路 Trace（P2 #10）

| 步骤 | 文件 | 操作 |
|---|---|---|
| ① | `observability/trace.py` | 保持 `AgentTraceRecorder` 不变 |
| ② | `observability/trace.py` | 新增 `RetrievalTraceRecorder`、`RagTraceRecorder`、`FusionTraceRecorder` |
| ③ | `data_intelligence/retrieval_router.py` | 检索时写入 Trace |
| ④ | `data_intelligence/fusion.py` | 融合时写入 Trace |
| ⑤ | `frontend/pages/AdminCenter.tsx` | Trace 详情展示检索/RAG/Fusion 步骤 |

---

## 八、每个阶段的关键约束

| 约束 | 含义 |
|---|---|
| **不删除已有有效代码** | `AnalystAgent`、`DataAnalysisWorkflow`、`DeterministicEmbeddingProvider` 等均保留。新功能通过新增类/方法叠加 |
| **保持接口兼容** | 所有 ABC 的抽象方法签名不改变。已有 API 端点的请求/响应 Schema 只增不减 |
| **避免大规模重构** | 不合并 `data_analysis/` 和 `analysis/`，不合并 `domain/` 和 `domains/`。架构污染在后续 minor 版本中逐步治理 |
| **不重新设计架构** | Agent + Harness + Workflow + Durable + Loop 的设计目标不变。所有新增代码在该目标下叠加 |

---

## 九、不在此路线图中的事项（显式推迟）

| 事项 | 推迟原因 |
|---|---|
| Legacy 路径退役（`AnalystAgent`） | 需要大规模迁移，属于重构范畴，留在路线图之后 |
| `domain/` 和 `domains/` 统一 | 架构治理，属于重构 |
| `data_analysis/` 和 `analysis/` 合并 | 同上 |
| 全部 10 个 Domain YAML 填充 | 阶段 5 只做 3 个，剩余按需求逐步添加 |
| 前端从状态路由迁移到 React Router | 无功能增益，纯工程偏好 |

---

## 十、风险与依赖

| 风险 | 缓解 |
|---|---|
| BGE 模型下载/加载耗时 | 阶段 4 添加模型缓存路径配置，支持从本地路径加载 |
| PostgreSQL 迁移打破 SQLite 兼容 | 阶段 4 通过 Repository 抽象隔离；SQLite 始终作为 fallback |
| 多领域 YAML 质量不足导致分析错误 | 阶段 5 每个领域至少配置 5 个指标 + 3 条业务规则 + 完整 Schema |
| Redis 不可用时系统崩溃 | 阶段 3 所有 Redis 调用包裹在 `try/except` 中，降级到内存/SQLite |

---

*路线图基于 PROJECT_HANDOVER_REPORT.md v1.0，后续根据实际开发进度滚动更新。*
