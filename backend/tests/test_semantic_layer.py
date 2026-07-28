import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from app.agents.sql_agent import SQLAgent
from app.data_analysis.domains import DataDomain
from app.data_analysis.nlu import NaturalLanguageUnderstanding
from app.semantic.repository import SQLiteSemanticRepository
from app.semantic.service import SemanticLayer


class SemanticLayerTests(unittest.TestCase):
    def test_get_metric_definition_from_yaml(self) -> None:
        semantic = SemanticLayer.from_directory("app/semantic")

        metric = semantic.get_metric_definition("sales_revenue")

        self.assertEqual(metric.name, "sales_revenue")
        self.assertEqual(metric.source_table, "sales_daily")
        self.assertEqual(metric.source_column, "revenue")
        self.assertEqual(metric.calculation.expression, "SUM(revenue)")

    def test_get_business_rule_from_yaml(self) -> None:
        semantic = SemanticLayer.from_directory("app/semantic")

        rule = semantic.get_business_rule("readonly_sql_only")

        self.assertEqual(rule.name, "readonly_sql_only")
        self.assertEqual(rule.severity, "required")

    def test_resolve_business_term_to_metric_and_field_mapping(self) -> None:
        semantic = SemanticLayer.from_directory("app/semantic")

        resolved = semantic.resolve_business_term("销售额", domain="enterprise_operations")

        self.assertEqual(resolved.metric.name, "sales_revenue")
        self.assertEqual(resolved.source_table, "sales_daily")
        self.assertEqual(resolved.source_column, "revenue")

    def test_database_repository_can_store_semantic_definitions(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "semantic.db"
            with closing(sqlite3.connect(db_path)) as conn:
                repository = SQLiteSemanticRepository(connection=conn)
                repository.initialize()
                repository.save_from_layer(SemanticLayer.from_directory("app/semantic"))
                loaded = SemanticLayer.from_repository(repository)

                self.assertEqual(
                    loaded.get_metric_definition("sales_revenue").source_column,
                    "revenue",
                )

    def test_sql_agent_requires_semantic_layer_before_generating_sql(self) -> None:
        intent = NaturalLanguageUnderstanding().parse(
            "Analyze sales revenue",
            DataDomain.ENTERPRISE_OPERATIONS,
        )
        schema = SemanticLayer.from_directory("app/semantic").to_data_source_schema("enterprise_operations")
        sql_agent = SQLAgent(sql_tool=None)  # type: ignore[arg-type]

        with self.assertRaises(RuntimeError):
            sql_agent.generate_sql(intent=intent, schema=schema)


if __name__ == "__main__":
    unittest.main()
