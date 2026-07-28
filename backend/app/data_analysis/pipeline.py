from dataclasses import dataclass

from app.data_analysis.analyzer import AnalysisSummary, PandasAnalyzer
from app.data_analysis.charts import ChartSpec, ChartSpecGenerator
from app.data_analysis.datasource import DataSource
from app.data_analysis.domains import DataDomain
from app.data_analysis.nlu import NaturalLanguageUnderstanding
from app.data_analysis.plan import AnalysisPlan
from app.data_analysis.report import AnalysisReport, ReportGenerator
from app.data_analysis.text_to_sql import SQLPlan, TextToSQLTranslator
from app.data_analysis.trace import AnalysisTrace


@dataclass(frozen=True)
class DataAnalysisResult:
    domain: DataDomain
    plan: AnalysisPlan
    sql: str
    sql_plan: SQLPlan
    row_count: int
    analysis: AnalysisSummary
    chart: ChartSpec
    report: AnalysisReport
    trace: AnalysisTrace


class DataAnalysisPipeline:
    def __init__(
        self,
        *,
        nlu: NaturalLanguageUnderstanding | None = None,
        translator: TextToSQLTranslator | None = None,
        analyzer: PandasAnalyzer | None = None,
        chart_generator: ChartSpecGenerator | None = None,
        report_generator: ReportGenerator | None = None,
    ) -> None:
        self._nlu = nlu or NaturalLanguageUnderstanding()
        self._translator = translator or TextToSQLTranslator()
        self._analyzer = analyzer or PandasAnalyzer()
        self._chart_generator = chart_generator or ChartSpecGenerator()
        self._report_generator = report_generator or ReportGenerator()

    async def run(
        self,
        *,
        question: str,
        datasource: DataSource,
        domain: DataDomain | None = None,
    ) -> DataAnalysisResult:
        intent = self._nlu.parse(question, domain)
        plan = AnalysisPlan(
            goal=question,
            steps=["intent.parse", "schema.inspect", "sql.generate", "sql.execute", "python.analyze", "chart.generate", "report.generate"],
        )
        schema = await datasource.inspect_schema()
        sql_plan = self._translator.translate(intent, schema)
        frame = await datasource.execute_query(sql_plan.sql)
        analysis = self._analyzer.analyze(frame)
        chart = self._chart_generator.generate(frame, metric_column=sql_plan.metric_column)
        report = self._report_generator.generate(
            question=question,
            domain=intent.domain,
            sql_plan=sql_plan,
            analysis=analysis,
            chart=chart,
        )
        return DataAnalysisResult(
            domain=intent.domain,
            plan=plan,
            sql=sql_plan.sql,
            sql_plan=sql_plan,
            row_count=len(frame),
            analysis=analysis,
            chart=chart,
            report=report,
            trace=AnalysisTrace(workflow_name="data_analysis").add_success("pipeline.run"),
        )
