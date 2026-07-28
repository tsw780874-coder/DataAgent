import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.agents.data_analyst import DataAnalystAgent
from app.data_analysis.datasource import SQLiteDataSource
from app.data_analysis.domains import DataDomain


class DataAnalystAgentTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "enterprise.db"
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute(
                "CREATE TABLE revenue_daily (date TEXT NOT NULL, revenue REAL NOT NULL, orders INTEGER NOT NULL)"
            )
            conn.executemany(
                "INSERT INTO revenue_daily(date, revenue, orders) VALUES (?, ?, ?)",
                [
                    ("2026-01-01", 100.0, 10),
                    ("2026-01-02", 110.0, 11),
                    ("2026-01-03", 500.0, 12),
                    ("2026-01-04", 130.0, 13),
                ],
            )
            conn.commit()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    async def test_analyzes_real_enterprise_sqlite_data_without_fake_results(self) -> None:
        agent = DataAnalystAgent()
        datasource = SQLiteDataSource(database_path=str(self.db_path))

        result = await agent.analyze(
            question="Analyze enterprise revenue trend and anomaly",
            datasource=datasource,
            domain=DataDomain.ENTERPRISE_OPERATIONS,
        )

        self.assertEqual(result.domain, DataDomain.ENTERPRISE_OPERATIONS)
        self.assertIn("revenue_daily", result.sql.lower())
        self.assertIn("select", result.sql.lower())
        self.assertEqual(result.row_count, 4)
        self.assertGreater(result.analysis.trend.change_rate, 0)
        self.assertIn("2026-01-03", [item["date"] for item in result.analysis.anomalies])
        self.assertEqual(result.chart.kind, "line")
        self.assertIn("收入", result.report.title)
        self.assertTrue(result.report.sections)

    async def test_analyzes_real_financial_economics_data(self) -> None:
        db_path = Path(self.temp_dir.name) / "finance.db"
        with closing(sqlite3.connect(db_path)) as conn:
            conn.execute("CREATE TABLE market_daily (date TEXT NOT NULL, price REAL NOT NULL)")
            conn.executemany(
                "INSERT INTO market_daily(date, price) VALUES (?, ?)",
                [("2026-01-01", 10.0), ("2026-01-02", 10.5), ("2026-01-03", 11.0)],
            )
            conn.commit()

        result = await DataAnalystAgent().analyze(
            question="Analyze financial market price trend",
            datasource=SQLiteDataSource(database_path=str(db_path)),
            domain=DataDomain.FINANCIAL_ECONOMICS,
        )

        self.assertEqual(result.domain, DataDomain.FINANCIAL_ECONOMICS)
        self.assertIn("market_daily", result.sql.lower())
        self.assertEqual(result.row_count, 3)
        self.assertEqual(result.chart.kind, "line")

    async def test_analyzes_real_public_sentiment_data(self) -> None:
        db_path = Path(self.temp_dir.name) / "sentiment.db"
        with closing(sqlite3.connect(db_path)) as conn:
            conn.execute("CREATE TABLE sentiment_daily (date TEXT NOT NULL, sentiment REAL NOT NULL, mentions INTEGER)")
            conn.executemany(
                "INSERT INTO sentiment_daily(date, sentiment, mentions) VALUES (?, ?, ?)",
                [("2026-01-01", 0.1, 100), ("2026-01-02", 0.2, 140), ("2026-01-03", -0.4, 220)],
            )
            conn.commit()

        result = await DataAnalystAgent().analyze(
            question="Analyze public sentiment trend",
            datasource=SQLiteDataSource(database_path=str(db_path)),
            domain=DataDomain.PUBLIC_SENTIMENT,
        )

        self.assertEqual(result.domain, DataDomain.PUBLIC_SENTIMENT)
        self.assertIn("sentiment_daily", result.sql.lower())
        self.assertEqual(result.row_count, 3)
        self.assertEqual(result.chart.kind, "line")

    async def test_rejects_non_readonly_sql_from_translator_boundary(self) -> None:
        datasource = SQLiteDataSource(database_path=str(self.db_path))

        with self.assertRaises(ValueError):
            await datasource.execute_query("DROP TABLE revenue_daily")


if __name__ == "__main__":
    unittest.main()
