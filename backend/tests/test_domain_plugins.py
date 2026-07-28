import unittest
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from app.domains import (
    DomainPlugin,
    DomainRegistry,
    create_default_domain_registry,
)
from app.domains.enterprise import EnterpriseDomainPlugin
from app.domains.placeholders import FutureDomainPlugin


class TinyDomainPlugin(DomainPlugin):
    @property
    def name(self) -> str:
        return "tiny"

    @property
    def display_name(self) -> str:
        return "Tiny"

    @property
    def status(self) -> str:
        return "active"


class DomainPluginTests(unittest.TestCase):
    def test_default_registry_registers_enterprise_and_future_placeholders(self) -> None:
        registry = create_default_domain_registry()

        self.assertIsInstance(registry.get("enterprise"), EnterpriseDomainPlugin)
        self.assertEqual(registry.get("enterprise").status, "active")
        self.assertIsInstance(registry.get("finance"), FutureDomainPlugin)
        self.assertIsInstance(registry.get("game"), FutureDomainPlugin)
        self.assertIsInstance(registry.get("medical"), FutureDomainPlugin)

    def test_registry_supports_dynamic_domain_registration(self) -> None:
        registry = DomainRegistry()

        registry.register(TinyDomainPlugin())

        self.assertEqual(registry.get("tiny").display_name, "Tiny")
        self.assertIn("tiny", registry.list_names())

    def test_enterprise_plugin_exposes_required_components(self) -> None:
        plugin = EnterpriseDomainPlugin()

        self.assertEqual(plugin.semantic_layer().get_metric_definition("sales_revenue").source_column, "revenue")
        self.assertIn("schema.inspect", plugin.analysis_template().steps)
        self.assertEqual(plugin.workflow_name, "enterprise_data_analysis")

    def test_future_plugin_keeps_interface_but_rejects_execution(self) -> None:
        plugin = FutureDomainPlugin(name="finance", display_name="Finance")

        with self.assertRaises(NotImplementedError):
            plugin.semantic_layer()


class EnterpriseDomainPluginWorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def test_enterprise_plugin_workflow_runs_real_sqlite_data(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            db_path = Path(temp_dir) / "enterprise.db"
            with closing(sqlite3.connect(db_path)) as conn:
                conn.execute("CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL, orders INTEGER NOT NULL)")
                conn.executemany(
                    "INSERT INTO sales_daily(date, revenue, orders) VALUES (?, ?, ?)",
                    [("2026-01-01", 10.0, 1), ("2026-01-02", 8.0, 1)],
                )
                conn.commit()

            plugin = EnterpriseDomainPlugin()
            datasource = plugin.data_connector_factory()(database_path=str(db_path))
            workflow = plugin.workflow_factory()(datasource=datasource)

            run = await workflow.run(question="Analyze sales decline", datasource=datasource)

            self.assertEqual(run.status, "completed")
            self.assertEqual(run.result.trace.workflow_name, "enterprise_data_analysis")
            self.assertEqual(run.result.row_count, 2)


if __name__ == "__main__":
    unittest.main()
