from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import RLock

from app.rag.schemas import RagImportHistoryRecord


class InMemoryRagImportHistoryStore:
    def __init__(self) -> None:
        self._lock = RLock()
        self._records: dict[str, RagImportHistoryRecord] = {}

    def save(self, record: RagImportHistoryRecord) -> None:
        with self._lock:
            self._records[record.id] = record

    def list(self, *, limit: int = 50) -> list[RagImportHistoryRecord]:
        with self._lock:
            records = list(self._records.values())
        return sorted(records, key=lambda record: record.created_at, reverse=True)[:limit]


class SQLiteRagImportHistoryStore:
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
                CREATE TABLE IF NOT EXISTS rag_import_history (
                    id TEXT PRIMARY KEY,
                    source_path TEXT NOT NULL,
                    domains_json TEXT NOT NULL,
                    dry_run INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    documents_found INTEGER NOT NULL,
                    documents_parsed INTEGER NOT NULL,
                    chunks_created INTEGER NOT NULL,
                    chunks_embedded INTEGER NOT NULL,
                    chunks_inserted INTEGER NOT NULL,
                    collection_name TEXT NOT NULL,
                    errors_json TEXT NOT NULL,
                    created_by_user_id TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute("CREATE INDEX IF NOT EXISTS idx_rag_import_history_created_at ON rag_import_history(created_at)")
            connection.commit()

    def save(self, record: RagImportHistoryRecord) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO rag_import_history (
                    id,
                    source_path,
                    domains_json,
                    dry_run,
                    status,
                    documents_found,
                    documents_parsed,
                    chunks_created,
                    chunks_embedded,
                    chunks_inserted,
                    collection_name,
                    errors_json,
                    created_by_user_id,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.source_path,
                    json.dumps(record.domains, ensure_ascii=False),
                    1 if record.dry_run else 0,
                    record.status,
                    record.documents_found,
                    record.documents_parsed,
                    record.chunks_created,
                    record.chunks_embedded,
                    record.chunks_inserted,
                    record.collection_name,
                    json.dumps(record.errors, ensure_ascii=False),
                    record.created_by_user_id,
                    record.created_at,
                ),
            )
            connection.commit()

    def list(self, *, limit: int = 50) -> list[RagImportHistoryRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM rag_import_history ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def _row_to_record(self, row: sqlite3.Row) -> RagImportHistoryRecord:
        return RagImportHistoryRecord(
            id=row["id"],
            source_path=row["source_path"],
            domains=json.loads(row["domains_json"]),
            dry_run=bool(row["dry_run"]),
            status=row["status"],
            documents_found=int(row["documents_found"]),
            documents_parsed=int(row["documents_parsed"]),
            chunks_created=int(row["chunks_created"]),
            chunks_embedded=int(row["chunks_embedded"]),
            chunks_inserted=int(row["chunks_inserted"]),
            collection_name=row["collection_name"],
            errors=json.loads(row["errors_json"]),
            created_by_user_id=row["created_by_user_id"],
            created_at=row["created_at"],
        )
