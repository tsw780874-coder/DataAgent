from dataclasses import dataclass

from app.agents.analyst_agent import AnalystAgent
from app.data_analysis.datasource import DataSource
from app.data_analysis.domains import DataDomain
from app.data_analysis.pipeline import DataAnalysisResult


@dataclass(frozen=True)
class DataAnalysisWorkflowRun:
    id: str
    status: str
    result: DataAnalysisResult


class DataAnalysisWorkflow:
    def __init__(self, *, analyst_agent: AnalystAgent) -> None:
        self._analyst_agent = analyst_agent

    async def run(
        self,
        *,
        question: str,
        datasource: DataSource,
        domain: DataDomain = DataDomain.ENTERPRISE_OPERATIONS,
    ) -> DataAnalysisWorkflowRun:
        result = await self._analyst_agent.analyze(question=question, datasource=datasource, domain=domain)
        return DataAnalysisWorkflowRun(id=result.trace.workflow_name, status="completed", result=result)
