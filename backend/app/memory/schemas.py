from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class CreateMemoryRequest(BaseModel):
    key: str = Field(min_length=1, max_length=128)
    value: str = Field(min_length=1, max_length=5000)
    category: str = Field(default="User Preference", min_length=1, max_length=128)
    source: str = Field(default="profile", max_length=128)
    confidence: float = Field(default=1.0, ge=0, le=1)
    enabled: bool = True


class UpdateMemoryRequest(BaseModel):
    key: str | None = Field(default=None, min_length=1, max_length=128)
    value: str | None = Field(default=None, min_length=1, max_length=5000)
    category: str | None = Field(default=None, min_length=1, max_length=128)
    source: str | None = Field(default=None, max_length=128)
    confidence: float | None = Field(default=None, ge=0, le=1)
    enabled: bool | None = None


@dataclass(frozen=True)
class MemoryRecord:
    id: str
    user_id: str
    key: str
    value: str
    category: str
    source: str = "profile"
    confidence: float = 1.0
    enabled: bool = True
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)
