from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class AgentPhase(StrEnum):
    PLAN = "plan"
    EXECUTE = "execute"
    REFLECT = "reflect"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class AgentState:
    run_id: str
    tenant_id: str
    user_id: str
    input_message: str
    phase: AgentPhase = AgentPhase.PLAN
    messages: list[str] = field(default_factory=list)
    artifacts: dict[str, Any] = field(default_factory=dict)
    memory: dict[str, Any] = field(default_factory=dict)
    tool_results: dict[str, Any] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)
    step_count: int = 0

    def copy(self) -> "AgentState":
        return AgentState(
            run_id=self.run_id,
            tenant_id=self.tenant_id,
            user_id=self.user_id,
            input_message=self.input_message,
            phase=self.phase,
            messages=list(self.messages),
            artifacts=dict(self.artifacts),
            memory=dict(self.memory),
            tool_results=dict(self.tool_results),
            errors=list(self.errors),
            step_count=self.step_count,
        )
