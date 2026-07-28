from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.runtime.state import AgentPhase, AgentState


@dataclass(frozen=True)
class NodeResult:
    updates: dict[str, Any] = field(default_factory=dict)
    next_phase: AgentPhase | None = None


class AgentNode(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Stable node name for trace and checkpoint metadata."""

    @abstractmethod
    async def run(self, state: AgentState) -> NodeResult:
        """Run this node and return state updates plus the next phase."""
