from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TraceStep:
    name: str
    status: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AnalysisTrace:
    workflow_name: str
    steps: list[TraceStep] = field(default_factory=list)

    def add_success(self, name: str, **metadata: Any) -> "AnalysisTrace":
        return AnalysisTrace(
            workflow_name=self.workflow_name,
            steps=[*self.steps, TraceStep(name=name, status="success", metadata=metadata)],
        )
