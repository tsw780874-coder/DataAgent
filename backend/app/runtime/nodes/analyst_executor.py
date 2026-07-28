"""ExecutorNode: SQL execution + Python analysis + Chart generation.

Wraps steps 5-7 of AnalystAgent.analyze().
"""

from __future__ import annotations

from time import perf_counter

from app.runtime.nodes import AgentNode, NodeResult
from app.runtime.state import AgentPhase, AgentState
from app.tools.chart_tool import ChartTool
from app.tools.python_analysis_tool import PythonAnalysisTool


class AnalystExecutorNode(AgentNode):
    """Execution phase: run SQL → analyze with Python → generate chart."""

    def __init__(
        self,
        *,
        python_tool: PythonAnalysisTool | None = None,
        chart_tool: ChartTool | None = None,
    ) -> None:
        self._python_tool = python_tool or PythonAnalysisTool()
        self._chart_tool = chart_tool or ChartTool()

    @property
    def name(self) -> str:
        return "analyst_executor"

    async def run(self, state: AgentState) -> NodeResult:
        sql_agent = state.artifacts["_sql_agent"]
        sql_plan = state.artifacts["sql_plan"]

        # Step 5: Execute SQL
        started = perf_counter()
        sql_result = await sql_agent.execute(sql_plan)
        sql_ms = int((perf_counter() - started) * 1000)

        frame = sql_result.query_result.frame
        metric_column = sql_plan.metric_column

        # Step 6: Python analysis
        started = perf_counter()
        analysis = await self._python_tool.analyze(frame)
        analysis_ms = int((perf_counter() - started) * 1000)

        # Step 7: Chart
        started = perf_counter()
        chart = await self._chart_tool.generate(frame, metric_column=metric_column)
        chart_ms = int((perf_counter() - started) * 1000)

        return NodeResult(
            updates={
                "artifacts": {
                    "_sql_result": sql_result,
                    "_analysis": analysis,
                    "_chart": chart,
                    # Checkpoint-safe metadata
                    "row_count": len(frame),
                    "trend_direction": analysis.trend.direction,
                    "trend_change_rate": analysis.trend.change_rate,
                    "chart_kind": chart.kind,
                    "chart_title": chart.title,
                },
                "messages": [
                    f"Executed SQL ({sql_ms}ms): {len(frame)} rows",
                    f"Analysis ({analysis_ms}ms): trend={analysis.trend.direction}",
                    f"Chart ({chart_ms}ms): {chart.kind}",
                ],
            },
            next_phase=AgentPhase.REFLECT,
        )
