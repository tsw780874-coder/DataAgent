from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MetricConfig:
    name: str
    description: str = ""
    expression: str = ""
    source_column: str = ""


@dataclass(frozen=True)
class AnalysisTemplateConfig:
    name: str
    goal: str
    steps: list[str] = field(default_factory=list)
    required_metrics: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DomainConfig:
    domain_name: str
    display_name: str
    description: str
    status: str = "placeholder"
    keywords: list[str] = field(default_factory=list)
    metrics: list[MetricConfig] = field(default_factory=list)
    data_sources: list[str] = field(default_factory=list)
    analysis_types: list[str] = field(default_factory=list)
    business_rules: list[str] = field(default_factory=list)
    workflow_name: str = "universal_domain_analysis"
    analysis_template: AnalysisTemplateConfig = field(
        default_factory=lambda: AnalysisTemplateConfig(
            name="universal_analysis_template",
            goal="通用领域分析模板",
        )
    )
