from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.domain.schemas import AnalysisTemplateConfig, DomainConfig, MetricConfig


class DomainConfigLoader:
    def __init__(self, config_dir: Path) -> None:
        self.config_dir = config_dir

    def load_all(self) -> list[DomainConfig]:
        if not self.config_dir.exists():
            return []
        return [self.load_file(path) for path in sorted(self.config_dir.glob("*.yaml"))]

    def load_file(self, path: Path) -> DomainConfig:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        if not isinstance(raw, dict):
            raise ValueError(f"Domain config must be a mapping: {path}")
        return self._parse(raw, path)

    def _parse(self, raw: dict[str, Any], path: Path) -> DomainConfig:
        domain_name = str(raw.get("domain_name") or path.stem).strip()
        display_name = str(raw.get("display_name") or domain_name).strip()
        description = str(raw.get("description") or "").strip()
        if not domain_name:
            raise ValueError(f"Domain config missing domain_name: {path}")

        template_raw = raw.get("analysis_template") or {}
        if not isinstance(template_raw, dict):
            raise ValueError(f"analysis_template must be a mapping: {path}")

        return DomainConfig(
            domain_name=domain_name,
            display_name=display_name,
            description=description,
            status=str(raw.get("status") or "placeholder"),
            keywords=self._string_list(raw.get("keywords")),
            metrics=self._metrics(raw.get("metrics")),
            data_sources=self._string_list(raw.get("data_sources")),
            analysis_types=self._string_list(raw.get("analysis_types")),
            business_rules=self._string_list(raw.get("business_rules")),
            workflow_name=str(raw.get("workflow_name") or f"{domain_name}_data_analysis"),
            analysis_template=AnalysisTemplateConfig(
                name=str(template_raw.get("name") or f"{domain_name}_analysis_template"),
                goal=str(template_raw.get("goal") or description or f"{display_name}领域分析"),
                steps=self._string_list(template_raw.get("steps")),
                required_metrics=self._string_list(template_raw.get("required_metrics")),
            ),
        )

    def _string_list(self, value: Any) -> list[str]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("Expected a list of strings")
        return [str(item) for item in value]

    def _metrics(self, value: Any) -> list[MetricConfig]:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("metrics must be a list")

        metrics: list[MetricConfig] = []
        for item in value:
            if isinstance(item, str):
                metrics.append(MetricConfig(name=item))
                continue
            if not isinstance(item, dict):
                raise ValueError("Each metric must be a string or mapping")
            metrics.append(
                MetricConfig(
                    name=str(item.get("name") or ""),
                    description=str(item.get("description") or ""),
                    expression=str(item.get("expression") or ""),
                    source_column=str(item.get("source_column") or ""),
                )
            )
        return metrics
