from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

from app.models.router import ModelTaskType


@dataclass(frozen=True)
class ModelRequest:
    messages: list[dict[str, str]]
    model: str | None = None
    task_type: ModelTaskType = ModelTaskType.NORMAL_ANALYSIS
    temperature: float = 0.7
    top_p: float = 0.95
    timeout_seconds: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ModelResponse:
    content: str
    model: str
    usage: dict[str, Any] = field(default_factory=dict)


class ModelGateway(ABC):
    @abstractmethod
    async def complete(self, request: ModelRequest) -> ModelResponse:
        """Return a non-streaming model response."""

    @abstractmethod
    def stream(self, request: ModelRequest) -> AsyncIterator[str]:
        """Stream model response deltas."""
