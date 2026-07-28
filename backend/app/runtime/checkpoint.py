from __future__ import annotations

import json
import sqlite3
from abc import ABC, abstractmethod
from collections import defaultdict
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from typing import Any

from app.runtime.state import AgentPhase, AgentState


class CheckpointStore(ABC):
    @abstractmethod
    def save(self, state: AgentState) -> None:
        """Persist an immutable snapshot of the current run state."""

    @abstractmethod
    def latest(self, run_id: str) -> AgentState | None:
        """Return the latest checkpoint for a run."""


class InMemoryCheckpointStore(CheckpointStore):
    def __init__(self) -> None:
        self._states: dict[str, list[AgentState]] = defaultdict(list)

    def save(self, state: AgentState) -> None:
        self._states[state.run_id].append(state.copy())

    def latest(self, run_id: str) -> AgentState | None:
        states = self._states.get(run_id, [])
        if not states:
            return None
        return states[-1].copy()

    def list(self, run_id: str) -> list[AgentState]:
        return [state.copy() for state in self._states.get(run_id, [])]


class SqliteCheckpointStore(CheckpointStore):
    """SQLite-backed checkpoint store for durable agent runs."""

    def __init__(self, db_path: str | Path) -> None:
        self._db_path = str(db_path)
        self._init_schema()

    def _init_schema(self) -> None:
        with closing(sqlite3.connect(self._db_path)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS agent_checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT NOT NULL,
                    step_count INTEGER NOT NULL DEFAULT 0,
                    phase TEXT NOT NULL,
                    state_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_checkpoint_run
                ON agent_checkpoints(run_id, step_count)
            """)
            conn.commit()

    def save(self, state: AgentState) -> None:
        state_dict = asdict(state)
        state_dict["phase"] = state.phase.value
        # Strip non-serializable artifacts (prefixed with _)
        if "artifacts" in state_dict:
            state_dict["artifacts"] = {k: v for k, v in state_dict["artifacts"].items() if not k.startswith("_")}
        with closing(sqlite3.connect(self._db_path)) as conn:
            conn.execute(
                "INSERT INTO agent_checkpoints (run_id, step_count, phase, state_json) VALUES (?, ?, ?, ?)",
                (state.run_id, state.step_count, state.phase.value, json.dumps(state_dict, ensure_ascii=False)),
            )
            conn.commit()

    def latest(self, run_id: str) -> AgentState | None:
        with closing(sqlite3.connect(self._db_path)) as conn:
            row = conn.execute(
                "SELECT state_json FROM agent_checkpoints WHERE run_id = ? ORDER BY step_count DESC LIMIT 1",
                (run_id,),
            ).fetchone()
        if row is None:
            return None
        return self._deserialize(json.loads(row[0]))

    def list(self, run_id: str) -> list[AgentState]:
        with closing(sqlite3.connect(self._db_path)) as conn:
            rows = conn.execute(
                "SELECT state_json FROM agent_checkpoints WHERE run_id = ? ORDER BY step_count",
                (run_id,),
            ).fetchall()
        return [self._deserialize(json.loads(row[0])) for row in rows]

    def delete_run(self, run_id: str) -> None:
        with closing(sqlite3.connect(self._db_path)) as conn:
            conn.execute("DELETE FROM agent_checkpoints WHERE run_id = ?", (run_id,))
            conn.commit()

    @staticmethod
    def _deserialize(data: dict[str, Any]) -> AgentState:
        phase_raw = data.pop("phase", "plan")
        try:
            phase = AgentPhase(phase_raw)
        except ValueError:
            phase = AgentPhase.PLAN
        return AgentState(
            run_id=data["run_id"],
            tenant_id=data["tenant_id"],
            user_id=data["user_id"],
            input_message=data["input_message"],
            phase=phase,
            messages=data.get("messages", []),
            artifacts=data.get("artifacts", {}),
            memory=data.get("memory", {}),
            tool_results=data.get("tool_results", {}),
            errors=data.get("errors", []),
            step_count=data.get("step_count", 0),
        )
