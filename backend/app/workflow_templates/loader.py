from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.workflow_templates.schemas import WorkflowStepTemplate, WorkflowTemplate


class WorkflowTemplateLoader:
    def __init__(self, template_dir: Path) -> None:
        self.template_dir = template_dir

    def load_all(self) -> list[WorkflowTemplate]:
        if not self.template_dir.exists():
            return []
        return [self.load_file(path) for path in sorted(self.template_dir.glob("*.yaml"))]

    def load_file(self, path: Path) -> WorkflowTemplate:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"Workflow template must be a mapping: {path}")
        return self._parse(raw, path)

    def _parse(self, raw: dict[str, Any], path: Path) -> WorkflowTemplate:
        template_name = str(raw.get("template_name") or path.stem).strip()
        description = str(raw.get("description") or "").strip()
        intent = str(raw.get("intent") or template_name).strip()
        pipeline_raw = raw.get("pipeline") or []
        if not template_name:
            raise ValueError(f"Workflow template missing template_name: {path}")
        if not isinstance(pipeline_raw, list) or not pipeline_raw:
            raise ValueError(f"Workflow template requires non-empty pipeline: {path}")

        return WorkflowTemplate(
            template_name=template_name,
            description=description,
            intent=intent,
            required_analysis_skills=self._string_list(raw.get("required_analysis_skills")),
            pipeline=[self._parse_step(step, path) for step in pipeline_raw],
            metadata=dict(raw.get("metadata") or {}),
        )

    def _parse_step(self, raw: Any, path: Path) -> WorkflowStepTemplate:
        if not isinstance(raw, dict):
            raise ValueError(f"Workflow step must be a mapping: {path}")
        step_id = str(raw.get("step_id") or "").strip()
        component = str(raw.get("component") or "").strip()
        if not step_id or not component:
            raise ValueError(f"Workflow step requires step_id and component: {path}")
        return WorkflowStepTemplate(
            step_id=step_id,
            component=component,
            description=str(raw.get("description") or ""),
            inputs=self._string_list(raw.get("inputs")),
            outputs=self._string_list(raw.get("outputs")),
            retryable=bool(raw.get("retryable", True)),
        )

    def _string_list(self, value: Any) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("Expected a list of strings")
        return [str(item) for item in value]
