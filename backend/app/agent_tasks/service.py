from __future__ import annotations

from dataclasses import asdict, is_dataclass, replace
from uuid import uuid4

from fastapi import HTTPException, status

from app.agents.analyst_agent import AnalystAgent
from app.agents.report_agent import ReportAgent
from app.agents.sql_agent import SQLAgent
from app.agent_tasks.schemas import AgentTask, AgentTaskEvent, AgentTaskStatus, utc_now_iso
from app.agent_tasks.store import InMemoryAgentTaskStore
from app.core.config import BACKEND_ROOT, get_settings
from app.data_analysis.domains import DataDomain
from app.datasources.service import DataSourceService
from app.semantic import SemanticLayer
from app.tools.chart_tool import ChartTool
from app.tools.python_analysis_tool import PythonAnalysisTool
from app.tools.sql_tool import SQLTool


class AgentTaskService:
    def __init__(self, *, store: InMemoryAgentTaskStore, datasource_service: DataSourceService | None = None) -> None:
        self._store = store
        self._datasource_service = datasource_service

    async def create_task(
        self,
        *,
        user_id: str,
        question: str,
        domain: str,
        datasource_id: str | None,
    ) -> AgentTask:
        task = AgentTask(
            id=f"task_{uuid4().hex}",
            user_id=user_id,
            question=question.strip(),
            status=AgentTaskStatus.QUEUED,
            domain=domain,
            datasource_id=datasource_id,
        )
        self._store.save_task(task)
        self._record_event(
            task_id=task.id,
            event=AgentTaskStatus.QUEUED,
            node="agent_task_service",
            payload={"message": "任务已创建，等待 Agent Runtime 调度"},
        )

        if not datasource_id:
            return self._fail_task(
                task,
                error="缺少真实数据源，无法执行数据分析任务。请先接入数据源后再发起分析。",
            )

        try:
            if getattr(get_settings(), "use_agent_runtime", False):
                return await self._run_with_runtime(task, user_id=user_id)
            return await self._run_analysis_task(task, user_id=user_id)
        except HTTPException:
            raise
        except Exception as exc:
            return self._fail_task(task, error=str(exc))

    def get_task(self, *, task_id: str, user_id: str, is_admin: bool) -> AgentTask:
        task = self._store.get_task(task_id)
        if task is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent task not found")
        if not is_admin and task.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent task not found")
        return task

    def list_tasks(self, *, user_id: str, is_admin: bool) -> list[AgentTask]:
        tasks = self._store.list_tasks()
        if not is_admin:
            tasks = [task for task in tasks if task.user_id == user_id]
        return sorted(tasks, key=lambda task: task.created_at, reverse=True)

    def list_events(self, *, task_id: str, user_id: str, is_admin: bool) -> list[AgentTaskEvent]:
        self.get_task(task_id=task_id, user_id=user_id, is_admin=is_admin)
        return self._store.list_events(task_id)

    async def _run_analysis_task(self, task: AgentTask, *, user_id: str) -> AgentTask:
        if self._datasource_service is None:
            return self._fail_task(task, error="DataSourceService is not configured for AgentTaskService")

        self._record_event(task_id=task.id, event=AgentTaskStatus.THINKING, node="planner_agent", payload={"question": task.question})
        self._record_event(task_id=task.id, event=AgentTaskStatus.SCHEMA_INSPECTING, node="sql_agent", payload={"datasource_id": task.datasource_id})
        datasource = self._datasource_service.runtime_datasource(
            datasource_id=task.datasource_id or "",
            user_id=user_id,
            is_admin=False,
        )
        self._record_event(task_id=task.id, event=AgentTaskStatus.SEMANTIC_RESOLVING, node="semantic_layer", payload={"domain": task.domain})
        self._record_event(
            task_id=task.id,
            event=AgentTaskStatus.PLANNING,
            node="planner_agent",
            payload={
                "steps": [
                    "intent.parse",
                    "schema.inspect",
                    "semantic.resolve",
                    "sql.generate",
                    "sql.execute",
                    "python.analyze",
                    "chart.generate",
                    "report.generate",
                ]
            },
        )
        self._record_event(task_id=task.id, event=AgentTaskStatus.SQL_GENERATING, node="sql_agent", payload={})
        self._record_event(task_id=task.id, event=AgentTaskStatus.SQL_EXECUTING, node="sql_tool", payload={})
        self._record_event(task_id=task.id, event=AgentTaskStatus.ANALYZING, node="python_analysis_tool", payload={})
        self._record_event(task_id=task.id, event=AgentTaskStatus.CHART_GENERATING, node="chart_tool", payload={})
        self._record_event(task_id=task.id, event=AgentTaskStatus.REPORT_GENERATING, node="report_agent", payload={})

        analyst = AnalystAgent(
            sql_agent=SQLAgent(
                sql_tool=SQLTool(datasource=datasource),
                semantic_layer=SemanticLayer.from_directory(str(BACKEND_ROOT / "app" / "semantic")),
            ),
            python_tool=PythonAnalysisTool(),
            chart_tool=ChartTool(),
            report_agent=ReportAgent(),
        )
        result = await analyst.analyze(
            question=task.question,
            datasource=datasource,
            domain=DataDomain(task.domain),
            task_id=task.id,
        )
        completed = replace(
            task,
            status=AgentTaskStatus.COMPLETED,
            result=self._analysis_result_to_payload(result),
            updated_at=utc_now_iso(),
        )
        self._store.save_task(completed)
        self._record_event(
            task_id=task.id,
            event=AgentTaskStatus.COMPLETED,
            node="agent_task_service",
            payload={"row_count": result.row_count, "report_title": result.report.title},
        )
        return completed

    def _fail_task(self, task: AgentTask, *, error: str) -> AgentTask:
        failed = replace(task, status=AgentTaskStatus.FAILED, error=error, updated_at=utc_now_iso())
        self._store.save_task(failed)
        self._record_event(
            task_id=failed.id,
            event=AgentTaskStatus.FAILED,
            node="agent_task_service",
            payload={"error": error},
        )
        return failed

    def _record_event(
        self,
        *,
        task_id: str,
        event: AgentTaskStatus,
        node: str,
        payload: dict,
    ) -> AgentTaskEvent:
        task_event = AgentTaskEvent(
            id=f"event_{uuid4().hex}",
            task_id=task_id,
            event=event,
            node=node,
            payload=payload,
        )
        self._store.append_event(task_event)
        return task_event

    async def _run_with_runtime(self, task: AgentTask, *, user_id: str) -> AgentTask:
        """Execute the analysis task via LangGraphAgentRuntime (feature-flag path)."""
        from app.runtime.agent_runtime import AgentContext, AgentInput
        from app.runtime.checkpoint import SqliteCheckpointStore
        from app.runtime.graph_runtime import LangGraphAgentRuntime
        from app.runtime.nodes import AnalystExecutorNode, AnalystPlannerNode, AnalystReflectionNode
        from app.memory.store import InMemoryMemoryStore
        from app.tools.registry import ToolRegistry
        from app.tools.chart_tool import ChartTool
        from app.tools.python_analysis_tool import PythonAnalysisTool
        from app.agents.report_agent import ReportAgent
        from app.semantic import SemanticLayer

        if self._datasource_service is None:
            return self._fail_task(task, error="DataSourceService is not configured")

        datasource = self._datasource_service.runtime_datasource(
            datasource_id=task.datasource_id or "",
            user_id=user_id,
            is_admin=False,
        )

        runtime = LangGraphAgentRuntime(
            planner=AnalystPlannerNode(
                semantic_layer=SemanticLayer.from_directory(str(BACKEND_ROOT / "app" / "semantic")),
            ),
            executor=AnalystExecutorNode(
                python_tool=PythonAnalysisTool(),
                chart_tool=ChartTool(),
            ),
            reflection=AnalystReflectionNode(report_agent=ReportAgent()),
            checkpoint_store=SqliteCheckpointStore(getattr(self._store, 'database_path', ':memory:')),
            memory_store=InMemoryMemoryStore(),
            tool_registry=ToolRegistry(),
            max_steps=8,
            max_retries=2,
        )

        # Inject datasource + domain into initial state
        original_build = runtime._context_manager.build_initial_state
        async def _build_with_datasource(agent_input):
            state = await original_build(agent_input)
            state.artifacts["_datasource"] = datasource
            state.artifacts["domain"] = task.domain
            return state
        runtime._context_manager.build_initial_state = _build_with_datasource  # type: ignore[method-assign]

        # Record events in real-time as each phase completes
        self._record_event(task_id=task.id, event=AgentTaskStatus.THINKING, node="agent_runtime", payload={"question": task.question})
        self._record_event(task_id=task.id, event=AgentTaskStatus.PLANNING, node="agent_runtime", payload={"steps": ["plan", "execute", "reflect"]})

        result = await runtime.run(AgentInput(
            message=task.question,
            context=AgentContext(
                tenant_id="default",
                user_id=user_id,
                trace_id=task.id,
            ),
        ))

        if result.confidence is None:
            return self._fail_task(task, error="\n".join(result.artifacts.get("errors", ["Unknown runtime error"])))

        row_count = result.artifacts.get("row_count", 0)
        report_title = result.artifacts.get("report_title", "Analysis Report")
        report_summary = result.artifacts.get("report_summary", "")
        report_sections = result.artifacts.get("report_sections", [])

        completed = replace(
            task,
            status=AgentTaskStatus.COMPLETED,
            result={
                "content": result.content,
                "confidence": result.confidence,
                "row_count": row_count,
                "report_title": report_title,
                "report_summary": report_summary,
                "report_sections": report_sections,
                "phase": result.artifacts.get("phase", "completed"),
            },
            updated_at=utc_now_iso(),
        )
        self._store.save_task(completed)
        self._record_event(task_id=task.id, event=AgentTaskStatus.COMPLETED, node="agent_runtime", payload={"row_count": row_count})
        return completed

    def _analysis_result_to_payload(self, result) -> dict:
        return {
            "domain": result.domain.value,
            "plan": self._to_plain(result.plan),
            "sql": result.sql,
            "sql_plan": self._to_plain(result.sql_plan),
            "row_count": result.row_count,
            "analysis": self._to_plain(result.analysis),
            "chart": self._to_plain(result.chart),
            "report": self._to_plain(result.report),
        }

    def _to_plain(self, value):
        if is_dataclass(value):
            return self._to_plain(asdict(value))
        if isinstance(value, dict):
            return {key: self._to_plain(item) for key, item in value.items()}
        if isinstance(value, list):
            return [self._to_plain(item) for item in value]
        if hasattr(value, "value"):
            return value.value
        return value
