from app.agents.analyst_agent import AnalystAgent
from app.agents.report_agent import ReportAgent
from app.agents.sql_agent import SQLAgent
from app.data_analysis.datasource import SQLiteDataSource
from app.domains.base import AnalysisTemplate, DataConnectorFactory, DomainPlugin, WorkflowFactory
from app.semantic import SemanticLayer
from app.tools.chart_tool import ChartTool
from app.tools.python_analysis_tool import PythonAnalysisTool
from app.tools.sql_tool import SQLTool
from app.workflows.data_analysis_workflow import DataAnalysisWorkflow


class EnterpriseDomainPlugin(DomainPlugin):
    @property
    def name(self) -> str:
        return "enterprise"

    @property
    def display_name(self) -> str:
        return "Enterprise Operations"

    @property
    def workflow_name(self) -> str:
        return "enterprise_data_analysis"

    def semantic_layer(self) -> SemanticLayer:
        return SemanticLayer.from_directory("app/semantic")

    def data_connector_factory(self) -> DataConnectorFactory:
        return lambda **kwargs: SQLiteDataSource(database_path=kwargs["database_path"])

    def analysis_template(self) -> AnalysisTemplate:
        return AnalysisTemplate(
            name="enterprise_sales_analysis",
            goal="Analyze enterprise operating metrics with semantic metrics and governed SQL.",
            steps=[
                "intent.parse",
                "schema.inspect",
                "analysis.plan",
                "sql.generate",
                "sql.execute",
                "python.analyze",
                "chart.generate",
                "report.generate",
            ],
            required_metrics=["sales_revenue", "order_count"],
        )

    def workflow_factory(self) -> WorkflowFactory:
        def factory(**kwargs) -> DataAnalysisWorkflow:
            datasource = kwargs["datasource"]
            semantic_layer = kwargs.get("semantic_layer") or self.semantic_layer()
            analyst = AnalystAgent(
                sql_agent=SQLAgent(
                    sql_tool=SQLTool(datasource=datasource),
                    semantic_layer=semantic_layer,
                ),
                python_tool=PythonAnalysisTool(),
                chart_tool=ChartTool(),
                report_agent=ReportAgent(),
            )
            return DataAnalysisWorkflow(analyst_agent=analyst)

        return factory
