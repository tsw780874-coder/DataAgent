from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class WorkflowStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class WorkflowInput:
    workflow_name: str
    payload: dict[str, Any]
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class WorkflowRun:
    id: str
    status: WorkflowStatus


class WorkflowEngine(ABC):
    @abstractmethod
    async def start(self, workflow_input: WorkflowInput) -> WorkflowRun:
        """Start a durable workflow run."""

    @abstractmethod
    async def get_status(self, workflow_run_id: str) -> WorkflowRun:
        """Return workflow run status."""
