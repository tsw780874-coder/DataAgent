from __future__ import annotations

from pathlib import Path

from app.workflow_templates.loader import WorkflowTemplateLoader
from app.workflow_templates.schemas import WorkflowTemplate


class WorkflowTemplateRegistry:
    def __init__(self, templates: list[WorkflowTemplate]) -> None:
        self._templates: dict[str, WorkflowTemplate] = {}
        for template in templates:
            self.register(template)

    @classmethod
    def from_default_templates(cls) -> "WorkflowTemplateRegistry":
        return cls.from_template_dir(default_workflow_template_dir())

    @classmethod
    def from_template_dir(cls, template_dir: Path) -> "WorkflowTemplateRegistry":
        return cls(WorkflowTemplateLoader(template_dir).load_all())

    def register(self, template: WorkflowTemplate) -> None:
        if template.template_name in self._templates:
            raise ValueError(f"Workflow template already registered: {template.template_name}")
        self._templates[template.template_name] = template

    def get_template(self, template_name: str) -> WorkflowTemplate:
        try:
            return self._templates[template_name]
        except KeyError as exc:
            raise KeyError(f"Workflow template is not registered: {template_name}") from exc

    def list_templates(self) -> list[WorkflowTemplate]:
        return [self._templates[name] for name in sorted(self._templates)]


def default_workflow_template_dir() -> Path:
    return Path(__file__).resolve().parent / "templates"
