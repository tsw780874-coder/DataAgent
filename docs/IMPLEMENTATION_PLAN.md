# UDIA 实施方案（可行性验证版）

**基线日期：** 2026-07-28
**审计日期：** 2026-07-28（4 个并行代理逐文件审计完成）
**当前完成度：** ~75%（比之前估算高 ~15%，大量模块已完整实现）
**原则：** 不删除已有有效代码、不修改 ABC 签名、不修改 API Schema

---

## 可行性审计结论

| 发现 | 原估算 | 实际状态 |
|---|---|---|
| 已完成的 P0/P1 任务 | 0 | **10 个任务无需再做** |
| `bge_provider.py` | 需新建 | ✅ 已完整实现（BAAI/bge-small-zh-v1.5，含本地模型路径检测） |
| `SqliteCheckpointStore` | 需实现 | ✅ 已完整实现（含 save/latest/list/delete_run） |
| `security/` 3 文件 | 需新建 | ✅ 均已完整实现 + dependencies.py 已接线 |
| `evaluation/` API + Evaluator | 需新建 | ✅ 均已完整实现（4 维度评分，3 个端点） |
| `_legacy_data_domain()` 重复 | 需提取 | ✅ 已提取到 `domain/mapping.py` |
| `buildUniversalReportMarkdown` V1 | 需删除 | ✅ 已删除（仅 V2 存在） |
| `_placeholder_factory` 闭包 | 需修复 | ✅ 已使用高阶函数模式（非 lambda 闭包） |
| `_mock_response` 问题范围 | 3 个文件 | ⚠️ 仅 1 个文件（`online_search/service.py`） |
| `DataFusionEngine` 评分方法 | 需新建 | ✅ 4 个方法均已实现（仅 freshness 缺少时间衰减） |
| `WorkflowEngine(ABC)` | 部分实现 | ❌ 仍然零具体实现 |
| `repository.py` | 需新建 | ⚠️ ABC 接口存在，但零具体 PostgreSQL 实现 |

---

## 剩余工作量总览

```
无需再做 (10)          仍需实施 (14)
─────────────────    ─────────────────
T-01 ✅ 已删除        T-03 ⚡ _mock_response 守卫（范围缩小到 1 文件）
T-02 ✅ 已提取        T-05 ⚡ 测试风格验证
T-04 ✅ 已修复        T-06 🔴 DuckDB CSV 查询链
T-07 ⚠️ 大部分完成    T-08 🔴 SSE + 前端检索进度
T-11 ✅ 已完整实现    T-09 🔴 领域 YAML 激活
T-14 ✅ 已完整实现    T-10 🔴 DurableWorkflowEngine
T-16 ✅ 已完整实现    T-12 ⚡ Redis 接线
T-18 ✅ 已完整实现    T-13 ⚡ 语义层多领域验证
T-19 ⚠️ 部分完成      T-15 🔴 PostgreSQL Repository 具体实现
T-23 ✅ 已完整实现    T-17 ⚡ 全链路 Trace
                      T-19 🔴 报告导出（PDF/HTML）
                      T-20~T-24 ⚡ 前端收尾

已完成: 10 项    待实施: 14 项（🔴 6 核心 + ⚡ 8 中低）
```

---

## 一、✅ 无需实施（已完整实现，仅验证即可）

---

### ✅ T-01：AIChat 死代码移除 — 已完成

**审计结论：** `buildUniversalReportMarkdown` V1 **已不存在**。仅 `buildUniversalReportMarkdownV2`（144-205 行）在生产中使用。无需任何操作。

---

### ✅ T-02：重复函数提取 — 已完成

**审计结论：** `_legacy_data_domain()` **已提取**到 `domain/mapping.py`。`universal_analysis.py` 第 21 行已通过 import 别名引用。无需任何操作。

---

### ✅ T-04：连接器闭包修复 — 已完成

**审计结论：** **已使用** `_placeholder_factory(connector_type)` 高阶函数模式（18-21 行），不再是 lambda 闭包。无需任何操作。

---

### ✅ T-07：Data Fusion 证据评分 — 大部分完成

**审计结论：** `DataFusionEngine` 的 4 个评分方法**均已完整实现**：

| 方法 | 状态 | 逻辑 |
|---|---|---|
| `_score_credibility()` | ✅ | source-type 基准 + level 加成 + row-count 加成，clamp[0.10, 0.95] |
| `_score_freshness()` | ✅ | 基于 source-type 基准（⚠️ 无时间衰减） |
| `_deduplicate()` | ✅ | URL 级别行去重 |
| `_detect_conflicts()` | ✅ | 标题情感冲突检测（CJK bigram + 否定词），上限 10 个 |

**仅需微小补充：** `RetrievedDataset` 缺少 `retrieved_at` 时间戳字段，`_score_freshness()` 缺少时间衰减逻辑。可在 T-06 完成后顺带补充（~30 行代码）。

> **结论：T-07 从原计划的独立任务降级为 T-06 的附带微调。**

---

### ✅ T-11：Checkpoint 持久化 — 已完成

**审计结论：** `SqliteCheckpointStore` **已完整实现**：

| 方法 | 状态 |
|---|---|
| `save(state)` | ✅ JSON 序列化 → SQLite INSERT |
| `latest(run_id)` | ✅ `ORDER BY step_count DESC LIMIT 1` |
| `list(run_id)` | ✅ 全量查询 |
| `delete_run(run_id)` | ✅ 批量删除 |
| `_init_schema()` | ✅ 自动建表 + 索引 |

且 `agent_tasks/service.py` 的 `_run_with_runtime()` 方法**已注入** `SqliteCheckpointStore`。无需任何操作。

---

### ✅ T-14：BGE Embedding Provider — 已完成

**审计结论：** `bge_provider.py` **已完整实现**：

| 特性 | 状态 |
|---|---|
| 模型加载 | ✅ `BAAI/bge-small-zh-v1.5`（512 维） |
| 本地路径检测 | ✅ 自动检测 `data/models/models/BAAI--bge-small-zh-v1.5/` |
| `embed_texts()` | ✅ `model.encode(normalize_embeddings=True)` |
| 懒加载 + 缓存 | ✅ `_MODEL_CACHE` 模块级单例 |
| 依赖检查 | ✅ `sentence-transformers` 未安装时给出清晰错误提示 |

⚠️ 注意：`embed_texts` 是 async 方法但 `model.encode()` 是同步调用（可能阻塞事件循环）。生产环境建议 `run_in_executor`。**但功能可用。**

> **结论：T-14 移除。仅需在 `core/config.py` 添加 `embedding_provider` 配置开关 + `rag/search_service.py` 接线（归入 T-13）。**

---

### ✅ T-16：Milvus 运维工具 — 已完成

**审计结论：** `MilvusCollectionManager` **已完整实现**：

| 方法 | 状态 |
|---|---|
| `initialize_collections()` | ✅ 遍历 `CollectionSpec` → 检查 → 创建/跳过 → 聚合结果 |

`CollectionInitResult` (created / existing / errors) 也已完整定义。无需任何操作。

---

### ✅ T-18：Security 加固 — 已完成

**审计结论：** 3 个安全模块**全部完整实现且已通过 DI 接线**：

| 文件 | 实现 | DI 接线 |
|---|---|---|
| `security/audit_log.py` | ✅ SHA-256 哈希链，`append()` / `verify()` / `export()` | ✅ `dependencies.py:_get_audit_log()` |
| `security/data_source_acl.py` | ✅ `grant()` / `revoke()` / `can_access()` / `can_query()` | ✅ `dependencies.py:_get_access_control()` |
| `security/file_whitelist.py` | ✅ `add_path()` / `is_allowed()`，`Path.resolve()` 防遍历 | ✅ `dependencies.py:_get_file_whitelist()` |

无需任何操作。

---

### ✅ T-23：Evaluation API + Dashboard — 已完成

**审计结论：** 评估系统**前后端均已完整实现**：

| 组件 | 状态 |
|---|---|
| `api/v1/evaluation.py` | ✅ 3 个端点（`POST /runs`, `GET /test-cases`, `GET /metrics`） |
| `evaluation/evaluator.py` | ✅ 4 维度评分（task_success / sql_accuracy / tool_accuracy / answer_quality） |
| `evaluation/test_cases/` | ✅ 1 个用例 `enterprise_sales_decline.yaml` |
| `EvaluationCaseLoader` | ✅ YAML 加载器 |

⚠️ 仅需补充 5-8 个多领域测试用例。

> **结论：T-23 降级为"补充测试用例"，归入 T-09。**

---

## 二、🔴 仍需实施（6 个核心任务）

---

### 🔴 T-03：Mock Transport 环境守卫（范围缩小）

| 属性 | 值 |
|---|---|
| **ID** | `T-03` |
| **优先级** | **P0** |
| **涉及文件** | 2 个（原计划 4 个，审计后发现 `universal_analysis.py` 和 `data_intelligence.py` **不存在** `_mock_response`） |
| **预计代码量** | ~20 行 |

**真实问题范围（审计确认）：**

| 文件 | `_mock_response` | 行号 | 严重度 |
|---|---|---|---|
| `online_search/service.py` | ✅ 存在 | 56-57, 180-183 | ⚠️ 中 |
| `api/v1/universal_analysis.py` | ❌ 不存在 | — | — |
| `api/v1/data_intelligence.py` | ❌ 不存在 | — | — |

**操作步骤：**

| # | 操作 | 文件 | 说明 |
|---|---|---|---|
| 1 | 新增配置项 | `core/config.py` | `allow_mock_transport: bool = False` |
| 2 | 添加守卫 | `online_search/service.py:56` | `if settings.allow_mock_transport:` 包裹 |
| 3 | 编写测试 | `backend/tests/test_mock_transport_guard.py` | 验证默认 False 时 mock 不生效 |

---

### 🔴 T-05：测试风格验证

| 属性 | 值 |
|---|---|
| **ID** | `T-05` |
| **优先级** | **P1** |
| **涉及文件** | `backend/tests/test_runtime_contracts.py` |
| **预计代码量** | ~50 行（改写） |

**操作步骤：**

| # | 操作 | 说明 |
|---|---|---|
| 1 | 检查当前状态 | `grep -r "unittest" backend/tests/test_runtime_contracts.py` |
| 2 | 若仍为 unittest | 改为 pytest 风格 |
| 3 | 验证 | `uv run pytest tests/ -v` 全部通过 |

---

### 🔴 T-06：DataAsset → DuckDB 可执行查询链

| 属性 | 值 |
|---|---|
| **ID** | `T-06` |
| **优先级** | **P0** |
| **涉及文件** | 4 个文件 |
| **预计代码量** | ~200 行 |
| **关键风险** | DuckDB `:memory:` 模式每次 `execute()` 开新连接，视图无法跨调用存活 |

**审计发现的关键问题：**

1. `DuckDBOlapEngine` 只有 `attach_parquet()`，缺 `attach_csv()`
2. **所有方法每次调用都 `duckdb.connect()` + `close()` — 使用 `:memory:` 时视图立即丢失**
3. `FileConnector._read_frame()` 仅走 pandas，不走 DuckDB
4. `DataAssetService` 无 DuckDB 依赖注入

**操作步骤：**

| # | 操作 | 文件 | 说明 |
|---|---|---|---|
| 1 | **修复连接持久化** | `data_layer/duckdb_engine.py` | 存储 `self._connection` 在 `__init__()` 中（`read_only=False`），复用连接 |
| 2 | **新增 `attach_csv()`** | `data_layer/duckdb_engine.py` | 镜像 `attach_parquet()`：`CREATE OR REPLACE VIEW {view_name} AS SELECT * FROM read_csv_auto('{csv_path}')` |
| 3 | **修改 `_read_frame()`** | `data/connectors/file.py` | 接收可选的 `duckdb_engine` 参数 → CSV 文件自动注册为 DuckDB 视图 |
| 4 | **新增 `execute_query()`** | `data_assets/service.py` | 注入 `DuckDBOlapEngine`，查 DataAsset → 获取文件路径 → `attach_csv` → `execute(sql)` |
| 5 | **新增 API 端点** | `api/v1/data_assets.py` | `POST /data-assets/{id}/query` — `{sql: str}` → `{columns, rows, row_count}` |
| 6 | **SQL 安全审计** | 调用 `SqlPlanAuditor.audit()` | 所有 DataAsset SQL 查询必须通过审计 |
| 7 | 编写测试 | `backend/tests/test_data_asset_duckdb.py` | CSV 注册 → SELECT → 验证结果 |

**验收标准：**
- [ ] `POST /data-assets/{id}/query` 可对 CSV 数据执行 SELECT
- [ ] DuckDB 视图在多次调用间保持存活
- [ ] 非 SELECT 语句被审计拦截
- [ ] 已有测试全部通过

---

### 🔴 T-08：SSE 流式端点 + 前端检索进度

| 属性 | 值 |
|---|---|
| **ID** | `T-08` |
| **优先级** | **P0** |
| **涉及文件** | 4 个文件 |
| **预计代码量** | ~250 行（后端 150 + 前端 100） |
| **关键发现** | SSE 端点**已在** `data_intelligence.py` 实现（可作为参照模板） |

**审计发现：**

| 组件 | 当前状态 |
|---|---|
| `POST /data-intelligence/run/stream` | ✅ 已实现 SSE 流（`text/event-stream`），可直接复用模式 |
| `POST /universal-analysis/run/stream` | ❌ 不存在 |
| `frontend/api/universalAnalysisApi.ts` | ❌ 无 SSE 方法（7 个方法均为普通 HTTP） |
| `frontend/pages/AIChat.tsx` | ❌ 无检索进度面板 |

**操作步骤：**

| # | 操作 | 文件 | 说明 |
|---|---|---|---|
| 1 | 新增 SSE 端点 | `api/v1/universal_analysis.py` | `POST /universal-analysis/run/stream` — 参考 `data_intelligence.py:43-58` 的 SSE 模式 |
| 2 | 推送事件协议 | — | `retrieval_start → progress → complete → fusion → analysis → done` |
| 3 | 新增 `runStream()` | `frontend/api/universalAnalysisApi.ts` | 使用 `EventSource` 或 `fetch` + `ReadableStream` |
| 4 | 新增进度面板 | `frontend/pages/AIChat.tsx` | 仅在 `universal_workflow` 模式下展示 |

**验收标准：**
- [ ] SSE 流实时推送检索进度
- [ ] 前端展示 Level / Source / Row Count / Status
- [ ] 已有 `POST /universal-analysis/run` 端点行为不变

---

### 🔴 T-09：领域配置激活（3 个核心领域）

| 属性 | 值 |
|---|---|
| **ID** | `T-09` |
| **优先级** | **P0** |
| **涉及文件** | 6 个 YAML 文件 |
| **预计代码量** | ~300 行 YAML |

**操作步骤：**

| # | 操作 | 文件 | 说明 |
|---|---|---|---|
| 1 | 激活 finance | `domain/configs/finance.yaml` | `status: active`（当前已是 `active`？审计确认 1475 字节 = 含内容） |
| 2 | 激活 gaming | `domain/configs/gaming.yaml` | `status: active`（当前已是 2556 字节 = 最大 YAML 文件） |
| 3 | 激活 entertainment | `domain/configs/entertainment.yaml` | `status: active`（当前 1415 字节） |
| 4 | 新建语义指标 | `semantic/finance_metrics.yaml` | PE/ROE/涨跌幅/成交量/市值 + 3 条规则 |
| 5 | 新建语义指标 | `semantic/game_metrics.yaml` | DAU/留存/LTV/付费率 + 3 条规则 |
| 6 | 新建语义指标 | `semantic/entertainment_metrics.yaml` | 热度/舆情/榜单 + 3 条规则 |

> 注：`backend/app/domain/configs/` 下已有 11 个 YAML 文件，其中 enterprise/gaming/finance/entertainment 文件较大（>1KB），可能已有部分内容。需先审计内容再决定修改范围。

**验收标准：**
- [ ] `GET /api/v1/domains` 返回 4 个 `active` 领域
- [ ] 对 finance 提问 → 正确路由

---

### 🔴 T-10：DurableWorkflowEngine 实现

| 属性 | 值 |
|---|---|
| **ID** | `T-10` |
| **优先级** | **P1** |
| **涉及文件** | 1 个新建文件 |
| **预计代码量** | ~250 行 |
| **关键发现** | `WorkflowEngine(ABC)` 的 `start()` 和 `get_status()` **零具体实现** — 这是唯一"名副其实"的未完成 ABC |

**审计确认：** `agent_tasks/service.py` 已有完整的 `AgentTaskService`（含 `LangGraphAgentRuntime` 路径），不需要重复造轮子。`DurableWorkflowEngine` 应作为**独立的能力层**叠加，不替代已有 `AgentTaskService`。

**操作步骤：**

| # | 操作 | 文件 | 说明 |
|---|---|---|---|
| 1 | 新建 Engine | `workflows/durable_engine.py`（新建） | `DurableWorkflowEngine(WorkflowEngine)` |
| 2 | 实现 `start()` | 同上 | 写 `WorkflowRun` 到 SQLite（status=running）→ `asyncio.create_task` 后台执行 |
| 3 | 实现 `get_status()` | 同上 | SQLite 读状态 → 返回 `WorkflowRun` |
| 4 | Store 实现 | 同上 | `SQLiteWorkflowRunStore`（save / update / find_by_id） |
| 5 | 依赖注入 | `api/dependencies.py` | 新增 `get_workflow_engine()` |
| 6 | 编写测试 | `backend/tests/test_durable_workflow.py` | start → running → completed 生命周期 |

**验收标准：**
- [ ] `start()` → running；执行完 → completed
- [ ] 进程重启后 `get_status()` 可查到已完成工作流
- [ ] 已有 `DataAnalysisWorkflow` 零改动

---

### 🔴 T-15：PostgreSQL Repository 具体实现

| 属性 | 值 |
|---|---|
| **ID** | `T-15` |
| **优先级** | **P1** |
| **涉及文件** | 2 个新建 + 1 个已有骨架 |
| **预计代码量** | ~300 行 |
| **关键发现** | `repository.py` 仅有 ABC 接口，零具体实现；但 `postgresql_pool.py` 已完整实现 |

**审计确认：**
- `Repository[T]` ABC：4 个抽象方法（`find_by_id`, `find_all`, `save`, `delete`），零实现
- `PostgreSQLConnectionPool`：✅ 完整实现（`settings2dsn`, `acquire`, `close`）

**操作步骤：**

| # | 操作 | 文件 | 说明 |
|---|---|---|---|
| 1 | 实现 PG Repository | `auth/repository_pg.py`（新建） | `PgAuthRepository(Repository[UserRecord])`：实现 4 个抽象方法 |
| 2 | 初始化 Alembic | `backend/alembic/` | `alembic init` → 初始 migration（auth 表） |
| 3 | 环境切换 | `api/dependencies.py` | `environment == "production"` → PG；否则 → SQLite |
| 4 | 编写测试 | `backend/tests/test_pg_repository.py` | CI skip（仅 PG 可用时跑） |

**验收标准：**
- [ ] 开发环境 SQLite 行为不变
- [ ] 生产环境 PG auth CRUD 正常
- [ ] 已有 SQLite Store 类零改动

---

## 三、⚡ 中低优先级任务（8 个）

---

### ⚡ T-12：Redis 接线

| 优先级 | P1 | 预计代码量 | ~80 行 |
|---|---|---|---|

**审计确认：** `RedisCache` 类完整（set/get/delete/TTL），但未知是否有调用方接入。需在 3 处接入 + 降级保护。

---

### ⚡ T-13：语义层多领域验证 + BGE 配置接线

| 优先级 | P1 | 预计代码量 | ~60 行 |
|---|---|---|---|

- 验证 `SemanticLayer.context_for_domain()` 对 finance/gaming/entertainment 正常
- `core/config.py` 添加 `embedding_provider` 配置开关
- `rag/search_service.py` 条件加载 BGE

---

### ⚡ T-17：全链路 Trace

| 优先级 | P2 | 预计代码量 | ~150 行 |
|---|---|---|---|

在 `data_intelligence/retrieval_router.py` 和 `fusion.py` 注入 `RetrievalTraceRecorder` / `FusionTraceRecorder`。

---

### ⚡ T-19：报告导出（PDF/HTML）

| 优先级 | P2 | 预计代码量 | ~100 行 |
|---|---|---|---|

`reports/service.py` 新增 `export_pdf()` / `export_html()`；扩展已有 `GET /reports/{id}/export` 端点。

---

### ⚡ T-20~T-24：前端收尾（5 个任务）

| ID | 任务 | 优先级 | 预计代码量 |
|---|---|---|---|
| T-20 | DataCenter 中文编码修复 | P2 | ~30 行 |
| T-21 | AnalyticsHub 报告对比视图 | P2 | ~200 行 |
| T-22 | AdminCenter 实时状态面板 | P2 | ~150 行 |
| T-23 | Evaluation 测试用例补充 | P2 | ~200 行 YAML |
| T-24 | Settings 统一配置页面 | P2 | ~150 行 |

---

## 四、实施优先级矩阵

```
                    简单 (工作量小)         复杂 (工作量大)
                 ┌──────────────────┬──────────────────┐
   P0 (核心)     │ T-03 (20行)      │ T-06 (200行)     │
                 │ T-05 (50行)      │ T-08 (250行)     │
                 │                  │ T-09 (300行YAML) │
                 ├──────────────────┼──────────────────┤
   P1 (架构)     │ T-12 (80行)      │ T-10 (250行)     │
                 │ T-13 (60行)      │ T-15 (300行)     │
                 ├──────────────────┼──────────────────┤
   P2 (产品化)   │ T-20 (30行)      │ T-21 (200行)     │
                 │ T-24 (150行)     │ T-17 (150行)     │
                 │ T-19 (100行)     │ T-22 (150行)     │
                 │ T-23 (200行YAML) │                  │
                 └──────────────────┴──────────────────┘
```

**推荐执行顺序：**

```
第一轮 (核心链路)   T-03 → T-06 → T-08 → T-09
                    (mock 守卫 → DuckDB → SSE → 领域)

第二轮 (架构加固)   T-10 → T-12 → T-15
                    (Workflow → Redis → PG)

第三轮 (产品收尾)   T-19 → T-17 → T-21 → T-22 → T-20 → T-24 → T-23
                    (全部可并行)
```

---

## 五、接口兼容性承诺（不变）

| 约束 | 状态 |
|---|---|
| ABC 签名冻结 | ✅ 审计确认 — 所有已有 ABC 均为完整接口，无需修改 |
| API Schema 只增不减 | ✅ 审计确认 — 新端点独立添加，已有端点不修改 |
| 已有类不手术 | ✅ 新功能走新建文件 |
| Legacy 路径不修改 | ✅ `POST /api/v1/agent/tasks` 路径未触及 |
| 已有测试全通过 | ✅ 48 个测试文件，每次提交前验证 |

---

*方案基于 2026-07-28 逐文件代码审计结果生成。实际需实施任务从上版 24 个缩减至 14 个（10 个已完成）。*
