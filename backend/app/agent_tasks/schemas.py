from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class AgentTaskStatus(StrEnum):
    QUEUED = "queued"
    THINKING = "thinking"
    PLANNING = "planning"
    SCHEMA_INSPECTING = "schema_inspecting"
    SEMANTIC_RESOLVING = "semantic_resolving"
    SQL_GENERATING = "sql_generating"
    SQL_EXECUTING = "sql_executing"
    ANALYZING = "analyzing"
    CHART_GENERATING = "chart_generating"
    REPORT_GENERATING = "report_generating"
    COMPLETED = "completed"
    FAILED = "failed"


class CreateAgentTaskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    datasource_id: str | None = Field(default=None, max_length=128)
    domain: str = Field(default="enterprise_operations", max_length=128)


class AgentTaskRead(BaseModel):
    id: str
    user_id: str
    question: str
    status: AgentTaskStatus
    domain: str
    datasource_id: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class AgentTask:
    id: str
    user_id: str
    question: str
    status: AgentTaskStatus
    domain: str
    datasource_id: str | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_read_model(self) -> AgentTaskRead:
        return AgentTaskRead(**asdict(self))


@dataclass(frozen=True)
class AgentTaskEvent:
    id: str
    task_id: str
    event: AgentTaskStatus
    node: str
    payload: dict[str, Any]
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["event"] = self.event.value
        return payload
