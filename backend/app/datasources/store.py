from __future__ import annotations

import json
import sqlite3
from threading import RLock
from pathlib import Path

from app.datasources.schemas import DataSourceRecord, DataSourceType


class InMemoryDataSourceStore:
    """Replaceable datasource metadata store for the first API contract."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._records: dict[str, DataSourceRecord] = {}

    def save(self, record: DataSourceRecord) -> None:
        with self._lock:
            self._records[record.id] = record

    def get(self, datasource_id: str) -> DataSourceRecord | None:
        with self._lock:
            return self._records.get(datasource_id)

    def list_for_user(self, user_id: str, *, include_all: bool = False) -> list[DataSourceRecord]:
        with self._lock:
            records = list(self._records.values())
        if include_all:
            return records
        return [record for record in records if record.owner_user_id == user_id]


class SQLiteDataSourceStore:
    """SQLite-backed datasource metadata repository.

    The method surface intentionally matches InMemoryDataSourceStore so the
    application service can later swap to a PostgreSQL implementation.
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
                CREATE TABLE IF NOT EXISTS datasources (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    owner_user_id TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.commit()

    def save(self, record: DataSourceRecord) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO datasources (id, name, type, owner_user_id, config_json, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    type = excluded.type,
                    owner_user_id = excluded.owner_user_id,
                    config_json = excluded.config_json,
                    updated_at = excluded.updated_at
                """,
                (
                    record.id,
                    record.name,
                    record.type.value,
                    record.owner_user_id,
                    json.dumps(record.config, ensure_ascii=False),
                    record.created_at,
                    record.updated_at,
                ),
            )
            connection.commit()

    def get(self, datasource_id: str) -> DataSourceRecord | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM datasources WHERE id = ?", (datasource_id,)).fetchone()
        return self._row_to_record(row) if row else None

    def list_for_user(self, user_id: str, *, include_all: bool = False) -> list[DataSourceRecord]:
        with self._connect() as connection:
            if include_all:
                rows = connection.execute("SELECT * FROM datasources ORDER BY created_at DESC").fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM datasources WHERE owner_user_id = ? ORDER BY created_at DESC",
                    (user_id,),
                ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def _row_to_record(self, row: sqlite3.Row) -> DataSourceRecord:
        return DataSourceRecord(
            id=row["id"],
            name=row["name"],
            type=DataSourceType(row["type"]),
            owner_user_id=row["owner_user_id"],
            config=json.loads(row["config_json"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
