# AgentRuntime 接入设计方案

**日期：** 2026-07-27
**状态：** 待实施
**原则：** 逐步实施，每步验证，可独立回滚，零破坏

---

## 一、目标

在不破坏现有 `AgentTaskService._run_analysis_task()` 的前提下，新增基于 `LangGraphAgentRuntime` 的执行路径，通过 feature-flag 切换。

## 二、架构设计

```
                       AgentTaskService.create_task()
                                │
                    settings.use_agent_runtime?
                           │              │
                     false  │              │ true
                            ▼              ▼
               _run_analysis_task()   _run_with_runtime()
               (现有代码, 零修改)      (新增代码)
                            │              │
                            ▼              ▼
                    AnalystAgent       LangGraphAgentRuntime
                    .analyze()         .run(AgentInput)
                            │              │
                            ▼              ▼
                    8步顺序管道         Plan→Execute→Reflect
                                        +Checkpoint+Retry
```

## 三、Feature Flag

```python
# core/config.py — 新增
use_agent_runtime: bool = False  # 默认关闭，不影响任何现有行为
```

## 四、分步实施计划

### 第 1 步：配置开关 (1 行, 0 风险)

- 文件：`core/config.py`
- 操作：新增 `use_agent_runtime: bool = False`
- 验证：`python -c "from app.core.config import get_settings; assert not get_settings().use_agent_runtime"`
- 回滚：删除该行

### 第 2 步：PlannerNode 实现 (新文件, 低风险)

- 文件：`runtime/nodes/analyst_planner.py` 新建
- 内容：包装 NLU.parse() + SQLAgent.inspect_schema() + AnalysisPlan + SQLAgent.generate_sql()
- 输入：`AgentState.input_message` + `AgentState.artifacts["datasource"]`
- 输出：`NodeResult(updates={"artifacts": {"intent", "schema", "sql_plan"}}, next_phase=EXECUTE)`
- 验证：单元测试 + 集成测试
- 回滚：删除文件

### 第 3 步：ExecutorNode 实现 (新文件, 中风险)

- 文件：`runtime/nodes/analyst_executor.py` 新建
- 内容：包装 SQLAgent.execute() + PythonAnalysisTool.analyze() + ChartTool.generate()
- 输入：`AgentState.artifacts["sql_plan"]` + `AgentState.artifacts["datasource"]`
- 输出：`NodeResult(updates={"artifacts": {"sql_result", "analysis", "chart"}}, next_phase=REFLECT)`
- 验证：单元测试 + 集成测试
- 回滚：删除文件

### 第 4 步：ReflectionNode 实现 (新文件, 低风险)

- 文件：`runtime/nodes/analyst_reflection.py` 新建
- 内容：包装 ReportAgent.generate() + 质量检查
- 输入：`AgentState` 所有 artifacts
- 输出：`NodeResult(updates={"messages": [报告Markdown], "artifacts": {"report"}}, next_phase=COMPLETED)`
- 验证：单元测试 + 集成测试
- 回滚：删除文件

### 第 5 步：AgentTaskService 集成 (关键步骤, 中风险)

- 文件：`agent_tasks/service.py`
- 操作：
  1. 新增 `_run_with_runtime()` 方法
  2. 在 `create_task()` 中根据 feature-flag 选择路径
  3. 事件记录改为在每个 Node 中实时调用
- 特征：
  - 旧方法 `_run_analysis_task()` 保留不动
  - 新方法 `_run_with_runtime()` 仅在 flag=true 时调用
- 验证：
  1. flag=false → 188 测试全过 (旧路径不变)
  2. flag=true → 新路径单元测试通过
  3. flag=true → 端到端 API 测试通过
- 回滚：删除新方法 + flag 改回 false

### 第 6 步：端到端验证

- 设置 `DATAAGENT_USE_AGENT_RUNTIME=true` 启动服务
- 调用 `POST /api/v1/agent/tasks` 创建分析任务
- 验证：SSE 事件实时推送、检查点持久化、重试机制
- 设置回 `false`，验证旧路径无影响

## 五、稳定性保障

| 保障措施 | 说明 |
|---------|------|
| Feature-flag 默认关闭 | 不主动开启不会触发新代码 |
| 旧代码零修改 | `_run_analysis_task()` 保留原样 |
| 每步独立验证 | 6 步各自可独立测试和回滚 |
| 188 测试基线 | 每步结束后验证 |
| 不可序列化对象隔离 | `_` 前缀的 artifacts 不写入 checkpoint |
| 超时保护 | max_steps=8 硬限制，单体异常 try/except |

## 六、不可序列化对象处理

`AgentState.artifacts` 中存放的 DataSource 连接、SQLAgent 实例等不可 JSON 序列化的对象，在 checkpoint 阶段处理：

```python
def _serializable_artifacts(artifacts: dict) -> dict:
    return {k: v for k, v in artifacts.items() if not k.startswith("_")}
```

执行时在 artifacts 中使用 `_datasource`, `_sql_agent` 等前缀保留原始对象，checkpoint 时过滤。

## 七、验证清单

- [ ] 第 1 步：config.py 编译通过
- [ ] 第 2 步：PlannerNode 单元测试通过
- [ ] 第 3 步：ExecutorNode 单元测试通过
- [ ] 第 4 步：ReflectionNode 单元测试通过
- [ ] 第 5 步：flag=false 时 188 测试全过
- [ ] 第 5 步：flag=true 时新路径 API 测试通过
- [ ] 第 6 步：端到端 SSE 实时推送 + Checkpoint + Retry
