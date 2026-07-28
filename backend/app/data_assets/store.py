from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import RLock

from app.data_assets.schemas import DataAssetRecord


class InMemoryDataAssetStore:
    """Volatile data asset registry used by tests or throwaway local runs."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._records: dict[str, DataAssetRecord] = {}

    def upsert_many(self, records: list[DataAssetRecord]) -> None:
        with self._lock:
            for record in records:
                self._records[record.dataset_id] = record

    def get(self, dataset_id: str) -> DataAssetRecord | None:
        with self._lock:
            return self._records.get(dataset_id)

    def list(self, *, domain: str | None = None) -> list[DataAssetRecord]:
        with self._lock:
            records = list(self._records.values())
        if domain:
            records = [record for record in records if record.domain == domain.lower()]
        return sorted(records, key=lambda record: (record.domain, record.dataset_id))


class SQLiteDataAssetStore:
    """SQLite-backed data asset registry.

    The method surface intentionally stays small so a PostgreSQL-backed
    implementation can replace it without changing API or Agent code.
    """

    def __init__(self, database_path: str) -> None:
        self.database_path = database_path
        if database_path != ":memory:":
            Path(database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS data_assets (
                    dataset_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    subdomain TEXT NOT NULL,
                    csv_path TEXT NOT NULL,
                    metadata_path TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    source_url TEXT NOT NULL,
                    format TEXT NOT NULL,
                    row_count INTEGER NOT NULL,
                    column_count INTEGER NOT NULL,
                    tags_json TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute("CREATE INDEX IF NOT EXISTS idx_data_assets_domain ON data_assets(domain)")
            connection.commit()

    def upsert_many(self, records: list[DataAssetRecord]) -> None:
        with self._connect() as connection:
            connection.executemany(
                """
                INSERT INTO data_assets (
                    dataset_id,
                    title,
                    domain,
                    subdomain,
                    csv_path,
                    metadata_path,
                    source_name,
                    source_url,
                    format,
                    row_count,
                    column_count,
                    tags_json,
                    metadata_json,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(dataset_id) DO UPDATE SET
                    title = excluded.title,
                    domain = excluded.domain,
                    subdomain = excluded.subdomain,
                    csv_path = excluded.csv_path,
                    metadata_path = excluded.metadata_path,
                    source_name = excluded.source_name,
                    source_url = excluded.source_url,
                    format = excluded.format,
                    row_count = excluded.row_count,
                    column_count = excluded.column_count,
                    tags_json = excluded.tags_json,
                    metadata_json = excluded.metadata_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                [self._to_row_values(record) for record in records],
            )
            connection.commit()

    def get(self, dataset_id: str) -> DataAssetRecord | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM data_assets WHERE dataset_id = ?", (dataset_id,)).fetchone()
        return self._row_to_record(row) if row else None

    def list(self, *, domain: str | None = None) -> list[DataAssetRecord]:
        with self._connect() as connection:
            if domain:
                rows = connection.execute(
                    "SELECT * FROM data_assets WHERE domain = ? ORDER BY domain, dataset_id",
                    (domain.lower(),),
                ).fetchall()
            else:
                rows = connection.execute("SELECT * FROM data_assets ORDER BY domain, dataset_id").fetchall()
        return [self._row_to_record(row) for row in rows]

    def _to_row_values(self, record: DataAssetRecord) -> tuple:
        return (
            record.dataset_id,
            record.title,
            record.domain,
            record.subdomain,
            record.csv_path,
            record.metadata_path,
            record.source_name,
            record.source_url,
            record.format,
            record.row_count,
            record.column_count,
            json.dumps(record.tags, ensure_ascii=False),
            json.dumps(record.metadata, ensure_ascii=False),
        )

    def _row_to_record(self, row: sqlite3.Row) -> DataAssetRecord:
        return DataAssetRecord(
            dataset_id=row["dataset_id"],
            title=row["title"],
            domain=row["domain"],
            subdomain=row["subdomain"],
            csv_path=row["csv_path"],
            metadata_path=row["metadata_path"],
            source_name=row["source_name"],
            source_url=row["source_url"],
            format=row["format"],
            row_count=int(row["row_count"]),
            column_count=int(row["column_count"]),
            tags=json.loads(row["tags_json"]),
            metadata=json.loads(row["metadata_json"]),
        )
