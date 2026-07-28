from pathlib import Path

import pandas as pd
import pytest

from app.analysis import AnalysisSkillEngine, AnalysisSkillInput
from app.domain import DomainKnowledgeRegistry, DomainRouter
from app.workflow_templates import WorkflowTemplateLoader, WorkflowTemplateRegistry
from app.workflow_templates.selector import WorkflowTemplateSelector


EXPECTED_PIPELINE = [
    "domain.route",
    "intent.analyze",
    "data_source.select",
    "data.retrieve",
    "analysis_skill.select",
    "analysis.execute",
    "visualization.generate",
    "report.generate",
]


def test_workflow_template_loader_discovers_yaml_templates_without_code_changes(tmp_path: Path) -> None:
    template_dir = tmp_path / "templates"
    template_dir.mkdir()
    (template_dir / "trend_analysis.yaml").write_text(
        """
template_name: trend_analysis
description: 通用趋势分析模板
intent: trend_analysis
required_analysis_skills:
  - trend
pipeline:
  - step_id: domain.route
    component: DomainRouter
  - step_id: intent.analyze
    component: IntentAnalyzer
  - step_id: data_source.select
    component: DataSourceRegistry
  - step_id: data.retrieve
    component: DataConnectorLayer
  - step_id: analysis_skill.select
    component: AnalysisSkillEngine
  - step_id: analysis.execute
    component: AnalysisSkillEngine
  - step_id: visualization.generate
    component: ChartTool
  - step_id: report.generate
    component: ReportAgent
""",
        encoding="utf-8",
    )

    templates = WorkflowTemplateLoader(template_dir).load_all()

    assert [template.template_name for template in templates] == ["trend_analysis"]
    assert templates[0].required_analysis_skills == ["trend"]
    assert [step.step_id for step in templates[0].pipeline] == EXPECTED_PIPELINE


def test_default_workflow_template_registry_contains_required_templates() -> None:
    registry = WorkflowTemplateRegistry.from_default_templates()

    names = {template.template_name for template in registry.list_templates()}

    assert {
        "trend_analysis",
        "comparison_analysis",
        "forecast_analysis",
        "sentiment_analysis",
        "root_cause_analysis",
        "anomaly_analysis",
    } <= names


def test_trend_template_declares_universal_analysis_flow_and_skill_binding() -> None:
    registry = WorkflowTemplateRegistry.from_default_templates()

    template = registry.get_template("trend_analysis")

    assert template.intent == "trend_analysis"
    assert template.required_analysis_skills == ["trend"]
    assert [step.step_id for step in template.pipeline] == EXPECTED_PIPELINE
    assert template.pipeline[0].component == "DomainRouter"
    assert template.pipeline[-1].component == "ReportAgent"


def test_root_cause_template_selects_root_cause_skill() -> None:
    registry = WorkflowTemplateRegistry.from_default_templates()

    template = registry.get_template("root_cause_analysis")

    assert template.intent == "root_cause_analysis"
    assert template.required_analysis_skills == ["root_cause"]


def test_workflow_template_registry_rejects_unknown_template() -> None:
    registry = WorkflowTemplateRegistry([])

    with pytest.raises(KeyError, match="Workflow template is not registered"):
        registry.get_template("missing")


def test_domain_intent_selects_template_whose_skills_run_in_analysis_engine() -> None:
    domain_registry = DomainKnowledgeRegistry.from_default_configs()
    domain_intent = DomainRouter(domain_registry).route("分析新能源汽车市场趋势")
    template = WorkflowTemplateSelector(WorkflowTemplateRegistry.from_default_templates()).select(domain_intent)

    frame = pd.DataFrame({"date": ["d1", "d2", "d3"], "metric": [10.0, 15.0, 20.0]})
    results = AnalysisSkillEngine.with_default_skills().run(
        template.required_analysis_skills,
        AnalysisSkillInput(frame=frame, metric_column="metric", time_column="date"),
    )

    assert template.template_name == "trend_analysis"
    assert [result.skill_name for result in results] == ["trend"]
