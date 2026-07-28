from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class SQLiteOnlineSearchStore:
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
                CREATE TABLE IF NOT EXISTS online_search_configs (
                    user_id TEXT PRIMARY KEY,
                    enabled INTEGER NOT NULL,
                    provider TEXT NOT NULL,
                    config_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS online_search_logs (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    query TEXT NOT NULL,
                    ok INTEGER NOT NULL,
                    result_count INTEGER NOT NULL,
                    error TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.commit()

    def get_config(self, user_id: str) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM online_search_configs WHERE user_id = ?", (user_id,)).fetchone()
        if not row:
            return None
        config = json.loads(row["config_json"])
        return {
            "enabled": bool(row["enabled"]),
            "provider": row["provider"],
            "updated_at": row["updated_at"],
            **config,
        }

    def save_config(self, user_id: str, *, enabled: bool, provider: str, config: dict[str, Any]) -> dict[str, Any]:
        updated_at = _now_iso()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO online_search_configs (user_id, enabled, provider, config_json, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    enabled = excluded.enabled,
                    provider = excluded.provider,
                    config_json = excluded.config_json,
                    updated_at = excluded.updated_at
                """,
                (user_id, int(enabled), provider, json.dumps(config, ensure_ascii=False), updated_at),
            )
            connection.commit()
        return {"enabled": enabled, "provider": provider, "updated_at": updated_at, **config}

    def add_log(
        self,
        *,
        user_id: str,
        provider: str,
        query: str,
        ok: bool,
        result_count: int = 0,
        error: str = "",
    ) -> dict[str, Any]:
        record = {
            "id": f"online_log_{uuid.uuid4().hex}",
            "user_id": user_id,
            "provider": provider,
            "query": query,
            "ok": ok,
            "result_count": result_count,
            "error": error,
            "created_at": _now_iso(),
        }
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO online_search_logs (id, user_id, provider, query, ok, result_count, error, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record["id"],
                    record["user_id"],
                    record["provider"],
                    record["query"],
                    int(record["ok"]),
                    record["result_count"],
                    record["error"],
                    record["created_at"],
                ),
            )
            connection.commit()
        return record

    def list_logs_for_user(self, user_id: str, *, include_all: bool = False, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as connection:
            if include_all:
                rows = connection.execute(
                    "SELECT * FROM online_search_logs ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            else:
                rows = connection.execute(
                    "SELECT * FROM online_search_logs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                    (user_id, limit),
                ).fetchall()
        return [self._row_to_log(row) for row in rows]

    def _row_to_log(self, row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "user_id": row["user_id"],
            "provider": row["provider"],
            "query": row["query"],
            "ok": bool(row["ok"]),
            "result_count": row["result_count"],
            "error": row["error"],
            "created_at": row["created_at"],
        }


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()
