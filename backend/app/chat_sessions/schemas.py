from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


ChatRole = Literal["user", "assistant", "system"]


class CreateChatSessionRequest(BaseModel):
    title: str = Field(default="新的数据分析", min_length=1, max_length=200)
    mode: str = Field(default="universal_workflow", max_length=64)
    datasource_id: str | None = Field(default=None, max_length=128)


class UpdateChatSessionRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    mode: str | None = Field(default=None, max_length=64)
    datasource_id: str | None = Field(default=None, max_length=128)


class CreateChatMessageRequest(BaseModel):
    role: ChatRole
    content: str = Field(min_length=1, max_length=50000)
    model_used: str | None = Field(default=None, max_length=128)
    metadata: dict[str, Any] = Field(default_factory=dict)


@dataclass(frozen=True)
class ChatSessionRecord:
    id: str
    user_id: str
    title: str
    mode: str
    datasource_id: str | None = None
    messages_count: int = 0
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
    archived_at: str | None = None


@dataclass(frozen=True)
class ChatMessageRecord:
    id: str
    session_id: str
    user_id: str
    role: ChatRole
    content: str
    model_used: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=utc_now_iso)
