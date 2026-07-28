from pathlib import Path

import pytest

from app.domain.loader import DomainConfigLoader
from app.domain.registry import DomainKnowledgeRegistry
from app.domain.router import DomainRouter


def test_domain_config_loader_discovers_yaml_domains_without_code_changes(tmp_path: Path) -> None:
    config_dir = tmp_path / "configs"
    config_dir.mkdir()
    (config_dir / "finance.yaml").write_text(
        """
domain_name: finance
display_name: 金融分析
description: 股票、宏观经济与金融市场分析
status: placeholder
keywords:
  - 股票
  - 金融
metrics:
  - name: close_price
    description: 收盘价
data_sources:
  - stock_api
analysis_types:
  - trend
business_rules:
  - 金融分析必须标注非投资建议
workflow_name: universal_domain_analysis
analysis_template:
  name: finance_trend_template
  goal: 金融趋势分析
  steps:
    - domain.route
    - data.retrieve
    - analysis.trend
  required_metrics:
    - close_price
""",
        encoding="utf-8",
    )

    domains = DomainConfigLoader(config_dir).load_all()

    assert [domain.domain_name for domain in domains] == ["finance"]
    assert domains[0].display_name == "金融分析"
    assert domains[0].analysis_template.steps == ["domain.route", "data.retrieve", "analysis.trend"]


def test_domain_registry_lists_built_in_configured_domains() -> None:
    registry = DomainKnowledgeRegistry.from_default_configs()

    names = {domain.domain_name for domain in registry.list_domains()}

    assert {"enterprise", "finance", "technology", "gaming", "entertainment", "healthcare", "education"} <= names
    enterprise = registry.get_domain("enterprise")
    assert enterprise.status == "active"
    assert enterprise.workflow_name == "enterprise_data_analysis"
    assert "schema.inspect" in enterprise.analysis_template.steps


def test_domain_router_uses_keyword_fallback_to_return_structured_intent() -> None:
    registry = DomainKnowledgeRegistry.from_default_configs()
    router = DomainRouter(registry)

    intent = router.route("分析新能源汽车市场趋势")

    assert intent.domain == "technology"
    assert intent.intent == "trend_analysis"
    assert "trend" in intent.analysis_types
    assert intent.routing_strategy == "keyword_fallback"


def test_domain_registry_rejects_unknown_domain() -> None:
    registry = DomainKnowledgeRegistry([])

    with pytest.raises(KeyError, match="Domain is not registered"):
        registry.get_domain("missing")
