from app.data_analysis.analyzer import AnalysisSummary
from app.data_analysis.charts import ChartSpec
from app.data_analysis.domains import DataDomain
from app.data_analysis.report import AnalysisReport, ReportGenerator
from app.data_analysis.text_to_sql import SQLPlan


class ReportAgent:
    def __init__(self, generator: ReportGenerator | None = None) -> None:
        self._generator = generator or ReportGenerator()

    async def generate(
        self,
        *,
        question: str,
        domain: DataDomain,
        sql_plan: SQLPlan,
        analysis: AnalysisSummary,
        chart: ChartSpec,
    ) -> AnalysisReport:
        return self._generator.generate(
            question=question,
            domain=domain,
            sql_plan=sql_plan,
            analysis=analysis,
            chart=chart,
        )
