from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from app.memory.schemas import MemoryRecord


class SQLiteUserMemoryStore:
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
                CREATE TABLE IF NOT EXISTS user_memories (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    enabled INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.commit()

    def create(self, record: MemoryRecord) -> MemoryRecord:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO user_memories (id, user_id, key, value, category, source, confidence, enabled, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.user_id,
                    record.key,
                    record.value,
                    record.category,
                    record.source,
                    record.confidence,
                    1 if record.enabled else 0,
                    record.created_at,
                    record.updated_at,
                ),
            )
            connection.commit()
        loaded = self.get(record.id)
        if loaded is None:
            raise RuntimeError("Created memory cannot be loaded")
        return loaded

    def get(self, memory_id: str) -> MemoryRecord | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM user_memories WHERE id = ?", (memory_id,)).fetchone()
        return self._row_to_record(row) if row else None

    def list_for_user(self, user_id: str) -> list[MemoryRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM user_memories WHERE user_id = ? ORDER BY updated_at DESC",
                (user_id,),
            ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def update(self, record: MemoryRecord) -> MemoryRecord:
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE user_memories
                SET key = ?, value = ?, category = ?, source = ?, confidence = ?, enabled = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    record.key,
                    record.value,
                    record.category,
                    record.source,
                    record.confidence,
                    1 if record.enabled else 0,
                    now,
                    record.id,
                ),
            )
            connection.commit()
        loaded = self.get(record.id)
        if loaded is None:
            raise RuntimeError("Updated memory cannot be loaded")
        return loaded

    def delete(self, memory_id: str) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM user_memories WHERE id = ?", (memory_id,))
            connection.commit()

    def _row_to_record(self, row: sqlite3.Row) -> MemoryRecord:
        return MemoryRecord(
            id=row["id"],
            user_id=row["user_id"],
            key=row["key"],
            value=row["value"],
            category=row["category"],
            source=row["source"],
            confidence=float(row["confidence"]),
            enabled=bool(row["enabled"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
