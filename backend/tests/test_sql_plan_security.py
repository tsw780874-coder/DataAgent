import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.data_analysis.schema import ColumnSchema, DataSourceSchema, TableSchema
from app.security.sql import SqlPlanAuditor, SqlPlanAuditStore


class SqlPlanAuditorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.schema = DataSourceSchema(
            tables=[
                TableSchema(
                    name="sales_daily",
                    columns=[
                        ColumnSchema(name="date", data_type="TEXT"),
                        ColumnSchema(name="revenue", data_type="REAL"),
                        ColumnSchema(name="orders", data_type="INTEGER"),
                        ColumnSchema(name="customer_email", data_type="TEXT"),
                    ],
                )
            ]
        )

    def test_auditor_injects_limit_and_marks_review_required(self) -> None:
        audit = SqlPlanAuditor().audit(
            sql="SELECT date, revenue AS metric FROM sales_daily ORDER BY date",
            schema=self.schema,
        )

        self.assertTrue(audit.allowed)
        self.assertTrue(audit.read_only)
        self.assertTrue(audit.requires_review)
        self.assertEqual(audit.sanitized_sql, "SELECT date, revenue AS metric FROM sales_daily ORDER BY date LIMIT 1000")
        self.assertEqual(audit.tables, ["sales_daily"])
        self.assertEqual(audit.columns, ["date", "revenue"])

    def test_auditor_rejects_mutating_sql(self) -> None:
        audit = SqlPlanAuditor().audit(sql="DROP TABLE sales_daily", schema=self.schema)

        self.assertFalse(audit.allowed)
        self.assertIn("Only SELECT queries are allowed", audit.violations)

    def test_auditor_rejects_multiple_statements(self) -> None:
        audit = SqlPlanAuditor().audit(
            sql="SELECT date, revenue FROM sales_daily; SELECT * FROM users",
            schema=self.schema,
        )

        self.assertFalse(audit.allowed)
        self.assertIn("Multiple SQL statements are not allowed", audit.violations)

    def test_auditor_rejects_system_table_access(self) -> None:
        audit = SqlPlanAuditor().audit(sql="SELECT name FROM sqlite_master", schema=self.schema)

        self.assertFalse(audit.allowed)
        self.assertIn("System table access is not allowed: sqlite_master", audit.violations)

    def test_auditor_rejects_unknown_table_and_column(self) -> None:
        audit = SqlPlanAuditor().audit(sql="SELECT price FROM market_daily", schema=self.schema)

        self.assertFalse(audit.allowed)
        self.assertIn("Table is not in whitelist: market_daily", audit.violations)
        self.assertIn("Column is not in whitelist: price", audit.violations)

    def test_auditor_flags_sensitive_columns_for_masking(self) -> None:
        audit = SqlPlanAuditor().audit(sql="SELECT customer_email FROM sales_daily", schema=self.schema)

        self.assertFalse(audit.allowed)
        self.assertEqual(audit.sensitive_columns, ["customer_email"])
        self.assertIn("Sensitive column requires masking: customer_email", audit.violations)


class SqlPlanAuditStoreTests(unittest.TestCase):
    def test_sql_plan_audit_store_persists_records(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            database_path = str(Path(temp_dir) / "state.sqlite3")
            store = SqlPlanAuditStore(database_path)
            audit = SqlPlanAuditor().audit(
                sql="SELECT date, revenue FROM sales_daily",
                schema=DataSourceSchema(
                    tables=[
                        TableSchema(
                            name="sales_daily",
                            columns=[
                                ColumnSchema(name="date", data_type="TEXT"),
                                ColumnSchema(name="revenue", data_type="REAL"),
                            ],
                        )
                    ]
                ),
            )

            record = store.save(
                user_id="user_1",
                datasource_id="ds_1",
                question="分析销售收入趋势",
                audit=audit,
            )

            loaded = store.get(record.id)
            self.assertIsNotNone(loaded)
            assert loaded is not None
            self.assertEqual(loaded.id, record.id)
            self.assertEqual(loaded.user_id, "user_1")
            self.assertEqual(loaded.audit.sanitized_sql, audit.sanitized_sql)


if __name__ == "__main__":
    unittest.main()
