from __future__ import annotations

from app.domain import DomainIntent
from app.workflow_templates.registry import WorkflowTemplateRegistry
from app.workflow_templates.schemas import WorkflowTemplate


class WorkflowTemplateSelector:
    def __init__(self, registry: WorkflowTemplateRegistry) -> None:
        self.registry = registry

    def select(self, domain_intent: DomainIntent) -> WorkflowTemplate:
        template_name = self._template_name_for_intent(domain_intent.intent, domain_intent.analysis_types)
        return self.registry.get_template(template_name)

    def _template_name_for_intent(self, intent: str, analysis_types: list[str]) -> str:
        intent_to_template = {
            "trend_analysis": "trend_analysis",
            "comparison_analysis": "comparison_analysis",
            "root_cause_analysis": "root_cause_analysis",
            "forecast_analysis": "forecast_analysis",
            "sentiment_analysis": "sentiment_analysis",
            "anomaly_analysis": "anomaly_analysis",
        }
        if intent in intent_to_template:
            return intent_to_template[intent]

        analysis_type_to_template = {
            "trend": "trend_analysis",
            "comparison": "comparison_analysis",
            "root_cause": "root_cause_analysis",
            "forecast": "forecast_analysis",
            "sentiment": "sentiment_analysis",
            "anomaly": "anomaly_analysis",
        }
        for analysis_type in analysis_types:
            if analysis_type in analysis_type_to_template:
                return analysis_type_to_template[analysis_type]
        return "trend_analysis"
