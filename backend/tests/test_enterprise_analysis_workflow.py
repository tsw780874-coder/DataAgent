import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.agents.analyst_agent import AnalystAgent
from app.agents.report_agent import ReportAgent
from app.agents.sql_agent import SQLAgent
from app.data_analysis.datasource import SQLiteDataSource
from app.data_analysis.domains import DataDomain
from app.semantic import SemanticLayer
from app.tools.chart_tool import ChartTool
from app.tools.python_analysis_tool import PythonAnalysisTool
from app.tools.sql_tool import SQLTool
from app.workflows.data_analysis_workflow import DataAnalysisWorkflow


class EnterpriseAnalysisWorkflowTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "operations.db"
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                """
                CREATE TABLE sales_daily (
                    date TEXT NOT NULL,
                    revenue REAL NOT NULL,
                    orders INTEGER NOT NULL,
                    marketing_spend REAL NOT NULL
                )
                """
            )
            conn.executemany(
                "INSERT INTO sales_daily(date, revenue, orders, marketing_spend) VALUES (?, ?, ?, ?)",
                [
                    ("2026-01-01", 200.0, 20, 30.0),
                    ("2026-01-02", 180.0, 18, 28.0),
                    ("2026-01-03", 120.0, 12, 26.0),
                    ("2026-01-04", 90.0, 9, 25.0),
                ],
            )
            conn.commit()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _analyst(self, datasource: SQLiteDataSource) -> AnalystAgent:
        return AnalystAgent(
            sql_agent=SQLAgent(
                sql_tool=SQLTool(datasource=datasource),
                semantic_layer=SemanticLayer.from_directory("app/semantic"),
            ),
            python_tool=PythonAnalysisTool(),
            chart_tool=ChartTool(),
            report_agent=ReportAgent(),
        )

    async def test_complete_enterprise_analysis_loop_uses_real_database_and_keeps_trace(self) -> None:
        datasource = SQLiteDataSource(database_path=str(self.db_path))

        result = await self._analyst(datasource).analyze(
            question="Analyze sales decline reasons this year",
            datasource=datasource,
            domain=DataDomain.ENTERPRISE_OPERATIONS,
        )

        self.assertEqual(result.domain, DataDomain.ENTERPRISE_OPERATIONS)
        self.assertEqual(result.row_count, 4)
        self.assertLess(result.analysis.trend.change_rate, 0)
        self.assertEqual(result.chart.kind, "line")
        self.assertIn("sales_daily", result.sql.lower())
        self.assertEqual(result.plan.goal, "Analyze sales decline reasons this year")
        self.assertIn("sql.execute", result.plan.steps)
        self.assertIn("销售", result.report.title)
        self.assertEqual(
            [step.name for step in result.trace.steps],
            [
                "intent.parse",
                "schema.inspect",
                "analysis.plan",
                "sql.generate",
                "sql.execute",
                "python.analyze",
                "chart.generate",
                "report.generate",
            ],
        )
        self.assertTrue(all(step.status == "success" for step in result.trace.steps))

    async def test_workflow_invokes_analyst_agent_and_returns_structured_result(self) -> None:
        datasource = SQLiteDataSource(database_path=str(self.db_path))
        workflow = DataAnalysisWorkflow(analyst_agent=self._analyst(datasource))

        run = await workflow.run(
            question="Analyze sales decline reasons this year",
            datasource=datasource,
            domain=DataDomain.ENTERPRISE_OPERATIONS,
        )

        self.assertEqual(run.status, "completed")
        self.assertEqual(run.result.domain, DataDomain.ENTERPRISE_OPERATIONS)
        self.assertEqual(run.result.trace.workflow_name, "enterprise_data_analysis")


if __name__ == "__main__":
    unittest.main()
