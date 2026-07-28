from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from app.chat_sessions.schemas import ChatMessageRecord, ChatSessionRecord


class SQLiteChatSessionStore:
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
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    datasource_id TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    archived_at TEXT
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    model_used TEXT,
                    metadata_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES chat_sessions(id)
                )
                """
            )
            connection.commit()

    def create_session(self, record: ChatSessionRecord) -> ChatSessionRecord:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO chat_sessions (id, user_id, title, mode, datasource_id, created_at, updated_at, archived_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.user_id,
                    record.title,
                    record.mode,
                    record.datasource_id,
                    record.created_at,
                    record.updated_at,
                    record.archived_at,
                ),
            )
            connection.commit()
        loaded = self.get_session(record.id)
        if loaded is None:
            raise RuntimeError("Created chat session cannot be loaded")
        return loaded

    def get_session(self, session_id: str) -> ChatSessionRecord | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT s.*,
                       COUNT(m.id) AS messages_count
                FROM chat_sessions s
                LEFT JOIN chat_messages m ON m.session_id = s.id
                WHERE s.id = ? AND s.archived_at IS NULL
                GROUP BY s.id
                """,
                (session_id,),
            ).fetchone()
        return self._row_to_session(row) if row else None

    def list_sessions(self, user_id: str, *, include_all: bool = False) -> list[ChatSessionRecord]:
        with self._connect() as connection:
            if include_all:
                rows = connection.execute(
                    """
                    SELECT s.*, COUNT(m.id) AS messages_count
                    FROM chat_sessions s
                    LEFT JOIN chat_messages m ON m.session_id = s.id
                    WHERE s.archived_at IS NULL
                    GROUP BY s.id
                    ORDER BY s.updated_at DESC
                    """
                ).fetchall()
            else:
                rows = connection.execute(
                    """
                    SELECT s.*, COUNT(m.id) AS messages_count
                    FROM chat_sessions s
                    LEFT JOIN chat_messages m ON m.session_id = s.id
                    WHERE s.user_id = ? AND s.archived_at IS NULL
                    GROUP BY s.id
                    ORDER BY s.updated_at DESC
                    """,
                    (user_id,),
                ).fetchall()
        return [self._row_to_session(row) for row in rows]

    def update_session(self, *, session_id: str, title: str | None, mode: str | None, datasource_id: str | None) -> ChatSessionRecord | None:
        current = self.get_session(session_id)
        if current is None:
            return None
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE chat_sessions
                SET title = ?, mode = ?, datasource_id = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    title or current.title,
                    mode or current.mode,
                    datasource_id if datasource_id is not None else current.datasource_id,
                    now,
                    session_id,
                ),
            )
            connection.commit()
        return self.get_session(session_id)

    def archive_session(self, session_id: str) -> None:
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            connection.execute("UPDATE chat_sessions SET archived_at = ?, updated_at = ? WHERE id = ?", (now, now, session_id))
            connection.commit()

    def add_message(self, record: ChatMessageRecord) -> ChatMessageRecord:
        now = datetime.now(UTC).isoformat()
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO chat_messages (id, session_id, user_id, role, content, model_used, metadata_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.session_id,
                    record.user_id,
                    record.role,
                    record.content,
                    record.model_used,
                    json.dumps(record.metadata, ensure_ascii=False),
                    record.created_at,
                ),
            )
            connection.execute("UPDATE chat_sessions SET updated_at = ? WHERE id = ?", (now, record.session_id))
            connection.commit()
        loaded = self.get_message(record.id)
        if loaded is None:
            raise RuntimeError("Created chat message cannot be loaded")
        return loaded

    def get_message(self, message_id: str) -> ChatMessageRecord | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM chat_messages WHERE id = ?", (message_id,)).fetchone()
        return self._row_to_message(row) if row else None

    def list_messages(self, session_id: str) -> list[ChatMessageRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM chat_messages WHERE session_id = ? ORDER BY created_at ASC",
                (session_id,),
            ).fetchall()
        return [self._row_to_message(row) for row in rows]

    def _row_to_session(self, row: sqlite3.Row) -> ChatSessionRecord:
        return ChatSessionRecord(
            id=row["id"],
            user_id=row["user_id"],
            title=row["title"],
            mode=row["mode"],
            datasource_id=row["datasource_id"],
            messages_count=int(row["messages_count"] or 0),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            archived_at=row["archived_at"],
        )

    def _row_to_message(self, row: sqlite3.Row) -> ChatMessageRecord:
        return ChatMessageRecord(
            id=row["id"],
            session_id=row["session_id"],
            user_id=row["user_id"],
            role=row["role"],
            content=row["content"],
            model_used=row["model_used"],
            metadata=json.loads(row["metadata_json"]),
            created_at=row["created_at"],
        )
