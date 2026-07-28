"""PlannerNode: NLU intent parsing + SQL plan generation.

Wraps the first 4 steps of AnalystAgent.analyze() into an AgentNode.
"""

from __future__ import annotations

from app.agents.sql_agent import SQLAgent
from app.data_analysis.datasource import DataSource
from app.data_analysis.domains import DataDomain
from app.data_analysis.nlu import NaturalLanguageUnderstanding
from app.data_analysis.plan import AnalysisPlan
from app.data_analysis.trace import AnalysisTrace
from app.runtime.nodes import AgentNode, NodeResult
from app.runtime.state import AgentPhase, AgentState
from app.semantic import SemanticLayer


class AnalystPlannerNode(AgentNode):
    """Planning phase: NLU → Schema → Plan → SQL generation."""

    def __init__(
        self,
        *,
        nlu: NaturalLanguageUnderstanding | None = None,
        semantic_layer: SemanticLayer | None = None,
        trace: AnalysisTrace | None = None,
    ) -> None:
        self._nlu = nlu or NaturalLanguageUnderstanding()
        self._semantic_layer = semantic_layer
        self._trace = trace or AnalysisTrace(workflow_name="agent_runtime_analysis")

    @property
    def name(self) -> str:
        return "analyst_planner"

    async def run(self, state: AgentState) -> NodeResult:
        from app.tools.sql_tool import SQLTool

        question = state.input_message
        domain_str = state.artifacts.get("domain", "enterprise")
        domain = _to_data_domain(domain_str)
        datasource: DataSource = state.artifacts["_datasource"]

        # Step 1: NLU
        intent = self._nlu.parse(question, domain)
        self._trace.add_success("intent.parse", domain=intent.domain.value)

        # Step 2: Schema inspection
        sql_tool = SQLTool(datasource=datasource)
        sql_agent = SQLAgent(
            sql_tool=sql_tool,
            semantic_layer=self._semantic_layer,
        )
        schema = await sql_agent.inspect_schema()
        self._trace.add_success("schema.inspect", tables=[t.name for t in schema.tables])

        # Step 3: Analysis Plan
        plan = AnalysisPlan(
            goal=question,
            steps=[
                "intent.parse", "schema.inspect", "analysis.plan",
                "sql.generate", "sql.execute", "python.analyze",
                "chart.generate", "report.generate",
            ],
        )
        self._trace.add_success("analysis.plan", steps=plan.steps)

        # Step 4: SQL generation
        sql_plan = sql_agent.generate_sql(intent=intent, schema=schema)
        self._trace.add_success("sql.generate", sql=sql_plan.sql)

        return NodeResult(
            updates={
                "artifacts": {
                    "intent": intent,
                    "schema": schema,
                    "plan": plan,
                    "sql_plan": sql_plan,
                    "_sql_agent": sql_agent,
                    "_trace": self._trace,
                },
                "messages": [
                    f"Plan: domain={intent.domain.value}, table={sql_plan.table_name}, metric={sql_plan.metric_column}"
                ],
            },
            next_phase=AgentPhase.EXECUTE,
        )


def _to_data_domain(domain_str: str) -> DataDomain:
    from app.domain.mapping import legacy_data_domain
    return legacy_data_domain(domain_str)
