from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from threading import RLock

from app.agent_tasks.schemas import AgentTask, AgentTaskEvent, AgentTaskStatus


class InMemoryAgentTaskStore:
    """Replaceable in-memory store for the first Agent Task API contract."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._tasks: dict[str, AgentTask] = {}
        self._events: dict[str, list[AgentTaskEvent]] = {}

    def save_task(self, task: AgentTask) -> None:
        with self._lock:
            self._tasks[task.id] = task

    def get_task(self, task_id: str) -> AgentTask | None:
        with self._lock:
            return self._tasks.get(task_id)

    def list_tasks(self) -> list[AgentTask]:
        with self._lock:
            return list(self._tasks.values())

    def append_event(self, event: AgentTaskEvent) -> None:
        with self._lock:
            self._events.setdefault(event.task_id, []).append(event)

    def list_events(self, task_id: str) -> list[AgentTaskEvent]:
        with self._lock:
            return list(self._events.get(task_id, []))


class SQLiteAgentTaskStore:
    """SQLite-backed Agent Task repository with the same surface as the memory store."""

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
                CREATE TABLE IF NOT EXISTS agent_tasks (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    status TEXT NOT NULL,
                    domain TEXT NOT NULL,
                    datasource_id TEXT,
                    result_json TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS agent_task_events (
                    id TEXT PRIMARY KEY,
                    task_id TEXT NOT NULL,
                    event TEXT NOT NULL,
                    node TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(task_id) REFERENCES agent_tasks(id)
                )
                """
            )
            connection.commit()

    def save_task(self, task: AgentTask) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO agent_tasks (
                    id, user_id, question, status, domain, datasource_id,
                    result_json, error, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    user_id = excluded.user_id,
                    question = excluded.question,
                    status = excluded.status,
                    domain = excluded.domain,
                    datasource_id = excluded.datasource_id,
                    result_json = excluded.result_json,
                    error = excluded.error,
                    updated_at = excluded.updated_at
                """,
                (
                    task.id,
                    task.user_id,
                    task.question,
                    task.status.value,
                    task.domain,
                    task.datasource_id,
                    json.dumps(task.result, ensure_ascii=False) if task.result is not None else None,
                    task.error,
                    task.created_at,
                    task.updated_at,
                ),
            )
            connection.commit()

    def get_task(self, task_id: str) -> AgentTask | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM agent_tasks WHERE id = ?", (task_id,)).fetchone()
        return self._row_to_task(row) if row else None

    def list_tasks(self) -> list[AgentTask]:
        with self._connect() as connection:
            rows = connection.execute("SELECT * FROM agent_tasks ORDER BY created_at DESC").fetchall()
        return [self._row_to_task(row) for row in rows]

    def append_event(self, event: AgentTaskEvent) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO agent_task_events (id, task_id, event, node, payload_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    event.id,
                    event.task_id,
                    event.event.value,
                    event.node,
                    json.dumps(event.payload, ensure_ascii=False),
                    event.created_at,
                ),
            )
            connection.commit()

    def list_events(self, task_id: str) -> list[AgentTaskEvent]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM agent_task_events WHERE task_id = ? ORDER BY created_at ASC",
                (task_id,),
            ).fetchall()
        return [self._row_to_event(row) for row in rows]

    def _row_to_task(self, row: sqlite3.Row) -> AgentTask:
        result_json = row["result_json"]
        return AgentTask(
            id=row["id"],
            user_id=row["user_id"],
            question=row["question"],
            status=AgentTaskStatus(row["status"]),
            domain=row["domain"],
            datasource_id=row["datasource_id"],
            result=json.loads(result_json) if result_json else None,
            error=row["error"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _row_to_event(self, row: sqlite3.Row) -> AgentTaskEvent:
        return AgentTaskEvent(
            id=row["id"],
            task_id=row["task_id"],
            event=AgentTaskStatus(row["event"]),
            node=row["node"],
            payload=json.loads(row["payload_json"]),
            created_at=row["created_at"],
        )
