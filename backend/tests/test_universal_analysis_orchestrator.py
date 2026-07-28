import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.data.connectors import DataRetrievalRequest, DataSourceCandidate
from app.universal_analysis import UniversalAnalysisOrchestrator, UniversalAnalysisRequest


class UniversalAnalysisOrchestratorTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "enterprise.db"
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL)")
            conn.executemany(
                "INSERT INTO sales_daily(date, revenue) VALUES (?, ?)",
                [("2026-01-01", 100.0), ("2026-01-02", 120.0), ("2026-01-03", 150.0)],
            )
            conn.commit()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    async def test_runs_universal_analysis_chain_with_real_sqlite_data(self) -> None:
        orchestrator = UniversalAnalysisOrchestrator.with_default_components()
        candidate = DataSourceCandidate(
            source_id="ds_enterprise",
            name="Enterprise SQLite",
            source_type="sqlite",
            connector_type="database",
            config={"database_path": str(self.db_path)},
        )

        result = await orchestrator.run(
            UniversalAnalysisRequest(
                question="分析企业销售收入趋势",
                data_sources=[candidate],
                retrieval_request=DataRetrievalRequest(
                    sql="SELECT date, revenue AS metric FROM sales_daily ORDER BY date",
                ),
                metric_column="metric",
                time_column="date",
            )
        )

        self.assertEqual(result.domain_intent.domain, "enterprise")
        self.assertEqual(result.workflow_template.template_name, "trend_analysis")
        self.assertEqual(result.selected_data_source.source_id, "ds_enterprise")
        self.assertEqual(result.data.row_count, 3)
        self.assertEqual([item.skill_name for item in result.analysis_results], ["trend"])
        self.assertEqual(result.analysis_results[0].summary["direction"], "up")
        self.assertEqual(result.chart.kind, "line")
        self.assertTrue(result.report.title)
        self.assertEqual(
            [step.name for step in result.trace.steps],
            [
                "domain.route",
                "workflow_template.select",
                "data_source.select",
                "data.retrieve",
                "analysis_skill.select",
                "analysis.execute",
                "visualization.generate",
                "report.generate",
            ],
        )

    async def test_fails_before_analysis_when_no_real_data_source_is_available(self) -> None:
        orchestrator = UniversalAnalysisOrchestrator.with_default_components()

        with self.assertRaisesRegex(ValueError, "No available data source"):
            await orchestrator.run(
                UniversalAnalysisRequest(
                    question="分析企业销售收入趋势",
                    data_sources=[],
                    retrieval_request=DataRetrievalRequest(sql="SELECT 1 AS metric"),
                    metric_column="metric",
                )
            )

    async def test_runs_root_cause_template_with_dimension_analysis(self) -> None:
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("CREATE TABLE channel_sales (period TEXT NOT NULL, channel TEXT NOT NULL, revenue REAL NOT NULL)")
            conn.executemany(
                "INSERT INTO channel_sales(period, channel, revenue) VALUES (?, ?, ?)",
                [
                    ("before", "organic", 100.0),
                    ("before", "paid", 100.0),
                    ("after", "organic", 80.0),
                    ("after", "paid", 40.0),
                ],
            )
            conn.commit()

        orchestrator = UniversalAnalysisOrchestrator.with_default_components()
        candidate = DataSourceCandidate(
            source_id="ds_enterprise",
            name="Enterprise SQLite",
            source_type="sqlite",
            connector_type="database",
            config={"database_path": str(self.db_path)},
        )

        result = await orchestrator.run(
            UniversalAnalysisRequest(
                question="分析企业销售下降原因",
                data_sources=[candidate],
                retrieval_request=DataRetrievalRequest(
                    sql="SELECT period, channel, revenue AS metric FROM channel_sales ORDER BY period, channel",
                ),
                metric_column="metric",
                time_column="period",
                dimension_column="channel",
            )
        )

        self.assertEqual(result.workflow_template.template_name, "root_cause_analysis")
        self.assertEqual([item.skill_name for item in result.analysis_results], ["root_cause"])
        self.assertEqual(result.analysis_results[0].evidence["contributors"][0]["dimension"], "paid")


if __name__ == "__main__":
    unittest.main()
