import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import pytest

from app.data.connectors import (
    DataConnectorLayer,
    DataConnectorRegistry,
    DataRetrievalRequest,
    DataSourceCandidate,
)
from app.datasources.schemas import DataSourceRecord, DataSourceType
from app.domain import DomainKnowledgeRegistry


def create_sqlite_database(path: Path) -> None:
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL)")
        conn.executemany(
            "INSERT INTO sales_daily(date, revenue) VALUES (?, ?)",
            [("2026-01-01", 100.0), ("2026-01-02", 120.0)],
        )
        conn.commit()


def test_data_source_registry_selects_database_candidate_from_domain_config(tmp_path: Path) -> None:
    db_path = tmp_path / "enterprise.db"
    create_sqlite_database(db_path)
    domain = DomainKnowledgeRegistry.from_default_configs().get_domain("enterprise")
    registry = DataConnectorRegistry.with_default_connectors()

    selected = registry.select_source(
        domain,
        [
            DataSourceCandidate(
                source_id="ds_sqlite",
                name="Enterprise SQLite",
                source_type="sqlite",
                connector_type="database",
                config={"database_path": str(db_path)},
            )
        ],
    )

    assert selected.source_id == "ds_sqlite"
    assert selected.connector_type == "database"
    assert selected.reason == "matched domain required source: database"


def test_data_source_candidate_adapts_existing_datasource_record(tmp_path: Path) -> None:
    db_path = tmp_path / "enterprise.db"
    create_sqlite_database(db_path)
    record = DataSourceRecord(
        id="ds_existing",
        name="Existing DataSource API Record",
        type=DataSourceType.SQLITE,
        owner_user_id="user_1",
        config={"database_path": str(db_path)},
    )

    candidate = DataSourceCandidate.from_datasource_record(record)

    assert candidate.source_id == "ds_existing"
    assert candidate.source_type == "sqlite"
    assert candidate.connector_type == "database"
    assert candidate.owner_user_id == "user_1"


class DataConnectorLayerAsyncTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "enterprise.db"
        create_sqlite_database(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _candidate(self) -> DataSourceCandidate:
        return DataSourceCandidate(
            source_id="ds_sqlite",
            name="Enterprise SQLite",
            source_type="sqlite",
            connector_type="database",
            config={"database_path": str(self.db_path)},
        )

    async def test_data_connector_layer_retrieves_real_sqlite_rows(self) -> None:
        layer = DataConnectorLayer(DataConnectorRegistry.with_default_connectors())

        result = await layer.retrieve(
            self._candidate(),
            DataRetrievalRequest(sql="SELECT date, revenue FROM sales_daily ORDER BY date"),
        )

        self.assertEqual(result.source_id, "ds_sqlite")
        self.assertEqual(result.row_count, 2)
        self.assertEqual(result.frame["revenue"].tolist(), [100.0, 120.0])

    async def test_database_connector_rejects_mutating_sql(self) -> None:
        layer = DataConnectorLayer(DataConnectorRegistry.with_default_connectors())

        with self.assertRaisesRegex(ValueError, "Only read-only SELECT queries are allowed"):
            await layer.retrieve(self._candidate(), DataRetrievalRequest(sql="DROP TABLE sales_daily"))

    async def test_unimplemented_external_connector_does_not_return_fake_data(self) -> None:
        layer = DataConnectorLayer(DataConnectorRegistry.with_default_connectors())
        candidate = DataSourceCandidate(
            source_id="news_api",
            name="News API",
            source_type="news_api",
            connector_type="api",
            config={},
        )

        with self.assertRaisesRegex(NotImplementedError, "api connector requires a concrete implementation"):
            await layer.retrieve(candidate, DataRetrievalRequest(query="AI 大模型发展趋势"))
