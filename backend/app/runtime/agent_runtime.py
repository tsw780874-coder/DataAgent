from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class AgentContext:
    tenant_id: str
    user_id: str
    trace_id: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AgentInput:
    message: str
    context: AgentContext
    attachments: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class AgentResult:
    content: str
    confidence: float | None = None
    artifacts: dict[str, Any] = field(default_factory=dict)


class AgentRuntime(ABC):
    @abstractmethod
    async def run(self, agent_input: AgentInput) -> AgentResult:
        """Run an agent with the supplied context and return a structured result."""
