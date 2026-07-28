# CLAUDE.md — DataAgent 开发规范

> **适用范围：** 本项目内所有 Claude Code 会话。任何偏离此规范的行为必须先获得人工确认。

---

## 一、项目目标

DataAgent（品牌名 **UDIA** — Universal Data Analyst Agent）是企业级自然语言数据分析智能体。

**设计目标：** Agent + Harness + Workflow + Durable + Loop

**核心能力：**
- 自然语言 → 领域路由 → 多级并行检索 → 数据融合 → 分析 → 图表 → 报告
- 两条分析路径：Legacy Enterprise Analysis（AnalystAgent）+ Universal Analysis（Orchestrator，推荐）

**当前完成度：约 60%**，详见 `DEVELOPMENT_ROADMAP.md`。

---

## 二、技术栈

### 后端
| 组件 | 技术 | 版本 |
|------|------|------|
| 语言 | Python | ≥ 3.14 |
| Web 框架 | FastAPI | — |
| 配置管理 | pydantic-settings | — |
| OLAP 引擎 | DuckDB | — |
| 关系数据库 | SQLite（本地）/ PostgreSQL（生产） | — |
| 缓存 | Redis | — |
| 向量存储 | Milvus | — |
| 嵌入模型 | DeterministicEmbedding（测试）/ BGE（生产） | — |
| 语义层 | PyYAML | — |
| 包管理 | uv | — |

### 前端
| 组件 | 技术 | 版本 |
|------|------|------|
| 语言 | TypeScript | ~5.8 |
| UI 框架 | React | ^19.0 |
| 构建工具 | Vite | ^6.2 |
| CSS | Tailwind CSS | ^4.1 |
| 动画 | Motion | ^12.23 |
| 图标 | Lucide React | ^0.546 |
| 包管理 | npm | — |

### LLM
- DeepSeek / Groq / Qwen / GLM（多 Provider，后端模型网关）
- Gemini（前端直连 `@google/genai`，仅 `/api/chat` 演示端点）

---

## 三、目录说明

```
DataAgent/
├── CLAUDE.md                          # 本文件 — 开发规范
├── DEVELOPMENT_ROADMAP.md             # 5 阶段开发路线图
├── PROJECT_HANDOVER_REPORT.md         # 项目接管报告（基线文档）
├── README.md                          # 项目简介
│
├── backend/                           # Python 后端
│   └── app/
│       ├── main.py                    # FastAPI 入口 + create_app() 工厂
│       ├── api/
│       │   ├── dependencies.py        # FastAPI 依赖注入（Service 实例化）
│       │   └── v1/                    # 18 个路由模块 + router.py（聚合）
│       ├── agents/                    # 4 个 Agent（Analyst/SQL/Report/DataAnalyst）
│       ├── runtime/                   # Agent 运行时（ABC + 状态 + 检查点）
│       ├── workflows/                 # 工作流引擎（ABC + DataAnalysisWorkflow）
│       ├── models/                    # 模型网关（路由/重试/降级/计费）
│       ├── tools/                     # SQL/Python/Chart 工具 + ToolRegistry
│       ├── data/connectors/           # 9 种数据连接器
│       ├── data_layer/                # PostgreSQL/DuckDB/Redis/SQLite + 采样器
│       ├── data_analysis/             # NLU/Text2SQL/趋势/异常/报告/图表
│       ├── data_intelligence/         # 数据情报层（并行检索 + 融合 + 降级）
│       ├── universal_analysis/        # 通用分析编排器
│       ├── domain/                    # 领域配置（11 个 YAML）
│       ├── domains/                   # 领域插件（1 实现 + 4 占位）
│       ├── semantic/                  # 语义层（YAML 指标/规则/字段映射）
│       ├── evaluation/                # 评估系统（4 维度）
│       ├── observability/             # Trace 追踪
│       ├── security/                  # SQL 安全审计
│       ├── rag/                       # RAG 搜索 + 管道
│       ├── vector_store/              # Milvus 向量存储
│       ├── embeddings/                # 嵌入管道
│       ├── memory/                    # 记忆系统（SQLite）
│       ├── online_search/             # Tavily/Brave/Baidu/天行等搜索
│       ├── external_providers/        # 配置驱动外部数据 Provider
│       ├── document_processing/       # 文档块/解析/摄取
│       ├── auth/                      # JWT 认证 + 用户管理
│       ├── core/                      # 配置（config.py）+ 日志
│       └── ...                        # agent_tasks, datasources, data_assets,
│                                      #   chat_sessions, reports, user_settings,
│                                      #   compliance, workflow_templates
│
├── frontend/                          # React SPA 前端
│   ├── main.tsx                       # 入口
│   ├── App.tsx                        # 根组件（状态路由）
│   ├── types.ts                       # 共享类型
│   ├── pages/                         # 12 个页面
│   ├── components/                    # 6 个通用组件
│   ├── api/                           # 16 个 API 调用模块
│   ├── auth/                          # AuthProvider + 权限 + 存储
│   └── preferences/                   # PreferencesProvider
│
├── data/                              # SQLite 数据库文件（gitignore）
├── docs/                              # 文档
├── assets/                            # 静态资源
│
├── server.ts                          # 开发服务器（Express + Vite + Gemini 演示端点）
├── package.json                       # 前端依赖 + 脚本
├── pyproject.toml                     # Python 项目元数据
├── tsconfig.json                      # TypeScript 配置
├── vite.config.ts                     # Vite 配置
└── .env.example                       # 环境变量模板
```

---

## 四、架构原则

### 4.1 核心约束（红线，不允许违反）

| 约束 | 说明 |
|------|------|
| **不删除已有有效代码** | `AnalystAgent`、`DataAnalysisWorkflow`、`DeterministicEmbeddingProvider` 等均保留 |
| **保持接口兼容** | 所有 ABC 的抽象方法签名不改变。API 端点的 Request/Response Schema **只增不减** |
| **避免大规模重构** | 不合并 `data_analysis/` 和 `analysis/`，不合并 `domain/` 和 `domains/` |
| **不重新设计架构** | 遵循 Agent + Harness + Workflow + Durable + Loop 设计目标 |
| **新功能通过新增叠加** | 新功能通过新建类/方法来实现，不在已有类中大规模修改 |

### 4.2 代码组织模式

每个功能模块遵循统一的分层结构：

```
module_name/
├── __init__.py        # 公开导出
├── schemas.py         # Pydantic 模型 / dataclass
├── service.py         # 业务逻辑（Service 类）
├── store.py           # 持久化（SQLite Store 类）
└── (可选) router stub # 如有 API，在 api/v1/ 中
```

ABC（抽象基类）模式：
- `base.py` 或模块根文件定义 ABC
- 具体实现放在同模块的新文件中
- 示例：`WorkflowEngine(ABC)` → 新文件 `durable_engine.py` 中实现 `DurableWorkflowEngine`

### 4.3 两条分析路径（可并存，不互相修改）

| 维度 | Legacy（AnalystAgent） | Universal（推荐，Orchestrator） |
|------|------------------------|--------------------------------|
| 入口 | `POST /api/v1/agent/tasks` | `POST /api/v1/universal-analysis/run` |
| 领域路由 | `NLU.parse()` | `DomainRouter.route()` |
| 数据获取 | 单源 SQLite | 多级并行检索 |
| 分析引擎 | `PandasAnalyzer` | `AnalysisSkillEngine` |

> **规则：** 新功能必须在 Universal 路径实现。Legacy 路径仅维护，不新增功能。

### 4.4 配置管理

- 所有配置通过 `Settings` 类（`backend/app/core/config.py`）集中管理
- 环境变量前缀：`DATAAGENT_`
- 配置文件优先级：`.env` 文件 → 环境变量
- 通过 `get_settings()` 获取（带 `@lru_cache` 单例）
- 严禁在业务代码中直接 `os.getenv()`，必须通过 `Settings` 类

---

## 五、编码规范

### 5.1 Python 后端

**风格：**
- `from __future__ import annotations` 作为每个文件的第一行导入
- 使用 `dataclass(frozen=True)` 定义不可变数据对象
- 使用 `Pydantic BaseModel` 定义 API Request/Response Schema
- ABC 使用 `abc.ABC` + `@abstractmethod`
- 类型注解必须完整（`dict[str, Any]` 而非 `dict`）
- Service 层接受 Store 实例作为构造参数（依赖注入）

**异步：**
- 路由处理器：涉及 I/O 的使用 `async def`，纯计算可用 `def`
- Service/Store 方法：数据库操作使用 `async def`

**示例（路由模式）：**
```python
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.some_module.service import SomeService

router = APIRouter(prefix="/some-prefix", tags=["some-tag"])

@router.get("/items")
def list_items(
    current_user: UserRead = Depends(get_current_user),
    service: SomeService = Depends(get_some_service),
) -> list[ItemRead]:
    return service.list_items(user_id=current_user.id)
```

**示例（Service 模式）：**
```python
class SomeService:
    def __init__(self, store: SomeStore) -> None:
        self._store = store

    def list_items(self, *, user_id: str) -> list[Item]:
        return self._store.find_by_user(user_id)
```

### 5.2 TypeScript 前端

**风格：**
- 路径别名：`@/` 映射到项目根目录
- 组件：函数组件 + Hooks
- API 调用：每个 API 模块封装在 `frontend/api/xxxApi.ts` 中，统一使用 `apiClient.ts` 中的 Axios/fetch 实例
- 认证：通过 `AuthProvider` 包裹，使用 `useAuth()` hook 获取用户状态

**目录约定：**
- `pages/` — 页面级组件（对应路由）
- `components/` — 可复用 UI 组件
- `api/` — API 调用函数（一个模块对应后端一个路由组）
- `auth/` — 认证相关（Provider / 类型 / 权限 / 存储）
- `preferences/` — 偏好设置

### 5.3 命名规范

| 语言 | 类型 | 规范 | 示例 |
|------|------|------|------|
| Python | 类名 | PascalCase | `AgentRuntime`, `SqlPlanAuditor` |
| Python | 函数/方法 | snake_case | `get_settings()`, `to_read_model()` |
| Python | 私有方法 | `_` 前缀 | `_services_for()` |
| Python | 常量 | UPPER_SNAKE | `BACKEND_ROOT` |
| TypeScript | 组件 | PascalCase | `AIChat.tsx` |
| TypeScript | 函数/变量 | camelCase | `apiClient`, `useAuth` |
| TypeScript | API 模块 | camelCase + Api 后缀 | `agentApi.ts` |
| 文件 | Python 模块 | snake_case | `agent_runtime.py` |
| 文件 | React 页面 | PascalCase | `AIChat.tsx` |
| 环境变量 | 全部 | UPPER_SNAKE + `DATAAGENT_` 前缀 | `DATAAGENT_JWT_SECRET` |

---

## 六、禁止事项

### 6.1 绝对禁止

1. **禁止删除已有有效代码** — 包括但不限于 `AnalystAgent`、`DataAnalysisWorkflow`、`DeterministicEmbeddingProvider`
2. **禁止修改 ABC 抽象方法签名** — 所有 `@abstractmethod` 签名不可改变
3. **禁止修改 API 端点的 Request/Response Schema** — 只能新增字段，不能删除或修改已有字段类型
4. **禁止在代码中硬编码密钥/密码** — 必须通过 `Settings` 类读取
5. **禁止在业务代码中直接 `os.getenv()`** — 使用 `get_settings()`
6. **禁止生成假数据来伪装功能** — 如果数据不可用，明确报错或返回空（参考 `FallbackStrategy` 的诚实模式）
7. **禁止在生产代码路径中使用 `_mock_response`** — 所有 mock 逻辑必须守卫在 `settings.allow_mock_transport` 条件内
8. **禁止使用 `unittest.TestCase` 风格编写新测试** — 统一使用 pytest

### 6.2 需审批才能做的事

1. 大规模重构（涉及 5+ 文件且改变接口）
2. 合并模块（如合并 `domain/` 和 `domains/`）
3. 退役 Legacy 路径
4. 修改 `.env.example` 中已有的配置项名称
5. 新增依赖（Python 包或 npm 包）— 优先使用已有依赖

---

## 七、测试要求

### 7.1 测试框架

| 层面 | 框架 | 位置 |
|------|------|------|
| 后端 API 测试 | pytest + FastAPI TestClient | `backend/tests/` |
| 后端单元测试 | pytest | `backend/tests/` |

### 7.2 测试规范

- **风格：** 纯 pytest（`def test_...` + `pytest.raises`），不使用 `unittest.TestCase`
- **命名：** `test_<模块名>.py`，函数名 `test_<功能描述>`（snake_case，可包含英文描述）
- **隔离：** 每个测试独立创建 `TestClient(create_app())`，不依赖全局状态
- **每新增功能必须写测试** — 至少覆盖 happy path + 主要错误路径

### 7.3 测试示例

```python
from fastapi.testclient import TestClient
from app.main import create_app


def test_health_endpoint_returns_service_identity() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
```

### 7.4 已有测试文件（39 个）

所有测试文件在 `backend/tests/` 下，覆盖全部核心模块。新功能的测试文件放在同一目录，遵循相同的命名约定。

---

## 八、数据库规范

### 8.1 数据库层次

| 数据库 | 用途 | 环境 |
|--------|------|------|
| SQLite | 主存储（auth / state / memory / compliance） | 本地开发 + 测试 |
| DuckDB | OLAP 分析查询（CSV/Parquet 数据） | 所有环境 |
| PostgreSQL | 关系存储（生产替代 SQLite） | 生产（阶段 4） |
| Redis | 缓存（SSE / Agent 状态 / Session 记忆） | 所有环境（阶段 3） |
| Milvus | 向量检索 | 所有环境 |

### 8.2 SQLite 规范

- 数据库文件放在 `backend/data/` 下，已加入 `.gitignore`
- auth 数据库和 state 数据库分离
- 使用 `sqlite3` 标准库（不用 SQLAlchemy ORM），通过 Store 类封装
- Store 类命名：`SQLite<Entity>Store`（如 `SQLiteAgentTaskStore`）

### 8.3 PostgreSQL 规范（阶段 4 实施）

- 通过 Repository 抽象隔离（`Repository[T]` ABC）
- SQLite 始终作为 fallback（`environment != "production"` 时使用 SQLite）
- Migration 使用 Alembic，放在 `backend/alembic/`
- 不直接替换已有 SQLite Store 类 — 新增 `*_pg.py` 实现

### 8.4 DuckDB 规范

- `DuckDBOlapEngine` 封装所有 DuckDB 操作
- CSV 数据通过 `attach_csv()` 创建视图（与 `attach_parquet()` 对称）
- 所有查询走 `SqlPlanAuditor` 安全检查后再执行

### 8.5 SQL 安全（红线）

所有动态 SQL 必须经过 `SqlPlanAuditor.audit()` 审查：
- SELECT-only 强制检查
- 禁止关键词：INSERT / UPDATE / DELETE / DROP / ALTER / CREATE / ATTACH / DETACH / REPLACE / TRUNCATE / PRAGMA / VACUUM
- 禁止 `SELECT *`
- 强制 LIMIT 上限（默认 1000）
- 敏感字段检测（password / token / email / phone / 身份证 等）
- 表/列白名单校验

---

## 九、Agent 开发规范

### 9.1 Agent 运行时模型

```
AgentRuntime(ABC)
    ├── run(agent_input: AgentInput) → AgentResult       ← 抽象方法，不可改签名
    └── LangGraphAgentRuntime                             ← 待实现（阶段 3）
```

```
AgentContext  (frozen dataclass)
    ├── tenant_id: str
    ├── user_id: str
    ├── trace_id: str
    └── metadata: dict

AgentInput  (frozen dataclass)
    ├── message: str
    ├── context: AgentContext
    └── attachments: list[str]

AgentResult  (frozen dataclass)
    ├── content: str
    ├── confidence: float | None
    └── artifacts: dict
```

### 9.2 Workflow 模型

```
WorkflowEngine(ABC)
    ├── start(workflow_input: WorkflowInput) → WorkflowRun  ← 抽象方法，不可改签名
    ├── get_status(workflow_run_id: str) → WorkflowRun       ← 抽象方法，不可改签名
    └── DurableWorkflowEngine                                ← 待实现（阶段 3）
```

### 9.3 Agent 开发规则

1. **所有 Agent 实现 `AgentRuntime` ABC** — 不接受其他接口
2. **AgentContext 必须包含 trace_id** — 用于全链路追踪
3. **AgentResult 必须设置 confidence** — 不可为 None（至少提供 0.0）
4. **Workflow 的状态转换必须通过 WorkflowEngine** — 不直接操作数据库
5. **新的 Agent 类型放在 `agents/` 目录下单独文件** — 不修改已有 Agent
6. **Checkpoint 通过 `CheckpointStore(ABC)` 接口** — 具体实现可切换（Memory / SQLite / Redis）
7. **不允许 Agent 直接操作文件系统** — 所有 I/O 通过 Data Connector 或 Service 层

### 9.4 Fallback 与降级规范

- 无数据时必须**明确拒绝**，不生成假数据（参考 `data_intelligence/fallback.py`）
- `fake_data_used` 标志必须设为 `False`
- 所有外部依赖（Redis / Milvus / PostgreSQL）的调用必须包裹 `try/except`，降级到 SQLite/内存
- `NotImplementedError` 比静默返回空数据更好 — 占位符必须显式报错

---

## 十、Git 规范

### 10.1 .gitignore 已覆盖
- `node_modules/`、`dist/`、`build/`
- `.env*`（保留 `.env.example`）
- `__pycache__/`、`*.py[cod]`
- SQLite 数据库文件（`backend/data/*.sqlite3*`）

### 10.2 提交规范
- 提交前确保已有测试通过
- 新功能附带测试
- 不提交 `.env` 文件（只提交 `.env.example` 模板）

---

## 十一、开发流程

### 执行顺序

1. **阅读基线文档** — `CLAUDE.md`（本文件）+ `PROJECT_HANDOVER_REPORT.md` + `DEVELOPMENT_ROADMAP.md`
2. **确定任务优先级** — 参考路线图中当前阶段，优先 P0 → P1 → P2
3. **遵循红线约束** — 不删除代码、不改接口、不重构、不重新设计架构
4. **TDD 开发** — 先写测试，再写实现
5. **接口兼容验证** — 确保既有 API 端点的 Request/Response 不变
6. **代码审查** — 提交前自查是否违反任何禁止事项

### 路线图当前阶段

参考 `DEVELOPMENT_ROADMAP.md`。如果路线图中的任务已完成，标记对应的 checkbox。

---

*本规范基于 2026-07-27 项目代码扫描和 PROJECT_HANDOVER_REPORT.md v1.0 生成。违反本规范的开发行为将被拒绝。*
