"""ReflectionNode: Report generation + quality check.

Wraps step 8 of AnalystAgent.analyze().
"""

from __future__ import annotations

from time import perf_counter

from app.agents.report_agent import ReportAgent
from app.data_analysis.nlu import QueryIntent
from app.data_analysis.report import AnalysisReport
from app.runtime.nodes import AgentNode, NodeResult
from app.runtime.state import AgentPhase, AgentState


class AnalystReflectionNode(AgentNode):
    """Reflection phase: generate report from all artifacts."""

    def __init__(self, *, report_agent: ReportAgent | None = None) -> None:
        self._report_agent = report_agent or ReportAgent()

    @property
    def name(self) -> str:
        return "analyst_reflection"

    async def run(self, state: AgentState) -> NodeResult:
        question = state.input_message
        intent: QueryIntent = state.artifacts["intent"]
        sql_plan = state.artifacts["sql_plan"]
        analysis = state.artifacts.get("_analysis")  # from ExecutorNode
        chart = state.artifacts.get("_chart")  # from ExecutorNode

        started = perf_counter()
        report: AnalysisReport = await self._report_agent.generate(
            question=question,
            domain=intent.domain,
            sql_plan=sql_plan,
            analysis=analysis,
            chart=chart,
        )
        report_ms = int((perf_counter() - started) * 1000)

        return NodeResult(
            updates={
                "artifacts": {
                    "report_title": report.title,
                    "report_summary": report.summary,
                    "report_sections": [{"heading": s.heading, "body": s.body} for s in report.sections],
                },
                "messages": [
                    f"Report ({report_ms}ms): {report.title}",
                    report.summary,
                    *[f"## {s.heading}\n{s.body}" for s in report.sections],
                ],
            },
            next_phase=AgentPhase.COMPLETED,
        )
