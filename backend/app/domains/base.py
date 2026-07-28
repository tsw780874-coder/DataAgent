from abc import ABC
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.data_analysis.datasource import DataSource
from app.semantic import SemanticLayer


DataConnectorFactory = Callable[..., DataSource]
WorkflowFactory = Callable[..., Any]


@dataclass(frozen=True)
class AnalysisTemplate:
    name: str
    goal: str
    steps: list[str] = field(default_factory=list)
    required_metrics: list[str] = field(default_factory=list)


class DomainPlugin(ABC):
    @property
    def name(self) -> str:
        raise NotImplementedError

    @property
    def display_name(self) -> str:
        raise NotImplementedError

    @property
    def status(self) -> str:
        return "active"

    @property
    def workflow_name(self) -> str:
        return f"{self.name}_data_analysis"

    def semantic_layer(self) -> SemanticLayer:
        raise NotImplementedError

    def data_connector_factory(self) -> DataConnectorFactory:
        raise NotImplementedError

    def analysis_template(self) -> AnalysisTemplate:
        raise NotImplementedError

    def workflow_factory(self) -> WorkflowFactory:
        raise NotImplementedError
