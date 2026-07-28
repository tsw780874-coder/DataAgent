from app.domains.base import AnalysisTemplate, DataConnectorFactory, DomainPlugin, WorkflowFactory
from app.semantic import SemanticLayer


class FutureDomainPlugin(DomainPlugin):
    def __init__(self, *, name: str, display_name: str) -> None:
        self._name = name
        self._display_name = display_name

    @property
    def name(self) -> str:
        return self._name

    @property
    def display_name(self) -> str:
        return self._display_name

    @property
    def status(self) -> str:
        return "placeholder"

    def semantic_layer(self) -> SemanticLayer:
        raise NotImplementedError(f"{self.display_name} domain semantic layer is not implemented yet")

    def data_connector_factory(self) -> DataConnectorFactory:
        raise NotImplementedError(f"{self.display_name} domain data connector is not implemented yet")

    def analysis_template(self) -> AnalysisTemplate:
        return AnalysisTemplate(
            name=f"{self.name}_analysis_template",
            goal=f"{self.display_name} domain analysis extension point",
            steps=[],
            required_metrics=[],
        )

    def workflow_factory(self) -> WorkflowFactory:
        raise NotImplementedError(f"{self.display_name} domain workflow is not implemented yet")
