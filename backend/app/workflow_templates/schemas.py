from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class WorkflowStepTemplate:
    step_id: str
    component: str
    description: str = ""
    inputs: list[str] = field(default_factory=list)
    outputs: list[str] = field(default_factory=list)
    retryable: bool = True


@dataclass(frozen=True)
class WorkflowTemplate:
    template_name: str
    description: str
    intent: str
    required_analysis_skills: list[str]
    pipeline: list[WorkflowStepTemplate]
    metadata: dict[str, Any] = field(default_factory=dict)
