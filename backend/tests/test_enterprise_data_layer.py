import unittest

from app.data_layer.connections import DatabaseSettings, PostgreSQLConnectionManager
from app.data_layer.redis_cache import RedisCache
from app.data_layer.schema_parser import FieldDescriptionRegistry, SchemaParser
from app.data_analysis.domains import DataDomain
from app.data_analysis.nlu import NaturalLanguageUnderstanding
from app.data_analysis.text_to_sql import TextToSQLTranslator
from app.semantic.loader import SemanticLayer


class RecordingRedisClient:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.expirations: dict[str, int] = {}

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.values[key] = value
        if ex is not None:
            self.expirations[key] = ex

    async def get(self, key: str) -> str | None:
        return self.values.get(key)

    async def delete(self, key: str) -> int:
        existed = key in self.values
        self.values.pop(key, None)
        return int(existed)


class EnterpriseDataLayerTests(unittest.IsolatedAsyncioTestCase):
    def test_postgresql_connection_manager_builds_dsn_without_connecting(self) -> None:
        manager = PostgreSQLConnectionManager(
            DatabaseSettings(
                host="db.internal",
                port=5432,
                database="operations",
                user="analytics",
                password="secret",
            )
        )

        self.assertEqual(
            manager.dsn(mask_password=True),
            "postgresql://analytics:***@db.internal:5432/operations",
        )

    def test_semantic_layer_loads_context_for_text_to_sql(self) -> None:
        semantic = SemanticLayer.from_directory("app/semantic")

        context = semantic.context_for_domain("enterprise_operations")

        self.assertIn("tables", context)
        self.assertIn("metrics", context)
        self.assertEqual(context["metrics"]["sales_revenue"]["source_column"], "revenue")

    def test_schema_parser_merges_field_descriptions(self) -> None:
        semantic = SemanticLayer.from_directory("app/semantic")
        parser = SchemaParser(field_registry=FieldDescriptionRegistry.from_semantic_layer(semantic))

        parsed = parser.parse_table(
            table_name="sales_daily",
            columns=[
                {"name": "date", "data_type": "DATE", "nullable": False},
                {"name": "revenue", "data_type": "NUMERIC", "nullable": False},
            ],
        )

        revenue = next(column for column in parsed.columns if column.name == "revenue")
        self.assertIn("销售收入", revenue.description)

    def test_text_to_sql_uses_semantic_layer_as_pre_context(self) -> None:
        semantic = SemanticLayer.from_directory("app/semantic")
        intent = NaturalLanguageUnderstanding().parse("分析今年销售下降原因", DataDomain.ENTERPRISE_OPERATIONS)
        schema = semantic.to_data_source_schema("enterprise_operations")

        plan = TextToSQLTranslator().translate(
            intent,
            schema,
            semantic_context=semantic.context_for_domain("enterprise_operations"),
        )

        self.assertEqual(plan.table_name, "sales_daily")
        self.assertEqual(plan.metric_column, "revenue")

    async def test_redis_cache_wraps_agent_state_and_sse_keys(self) -> None:
        client = RecordingRedisClient()
        cache = RedisCache(client=client, namespace="udia")

        await cache.set_agent_state("run-1", {"phase": "execute"}, ttl_seconds=30)
        await cache.publish_sse_message("run-1", {"delta": "hello"}, ttl_seconds=10)

        self.assertEqual(await cache.get_agent_state("run-1"), {"phase": "execute"})
        self.assertEqual(await cache.get_sse_message("run-1"), {"delta": "hello"})
        self.assertEqual(client.expirations["udia:agent_state:run-1"], 30)
        self.assertEqual(client.expirations["udia:sse:run-1"], 10)


if __name__ == "__main__":
    unittest.main()
