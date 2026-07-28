from app.data_analysis.datasource import DataSource
from app.data_analysis.domains import DataDomain
from app.data_analysis.pipeline import DataAnalysisPipeline, DataAnalysisResult


class DataAnalystAgent:
    """Thin orchestration agent for real data analysis workflows."""

    def __init__(self, pipeline: DataAnalysisPipeline | None = None) -> None:
        self._pipeline = pipeline or DataAnalysisPipeline()

    async def analyze(
        self,
        *,
        question: str,
        datasource: DataSource,
        domain: DataDomain | None = None,
    ) -> DataAnalysisResult:
        return await self._pipeline.run(question=question, datasource=datasource, domain=domain)
