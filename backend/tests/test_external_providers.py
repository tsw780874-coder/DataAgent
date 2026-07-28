import asyncio
from pathlib import Path

import httpx

from app.data.connectors import DataConnectorLayer, DataConnectorRegistry, DataRetrievalRequest, DataSourceCandidate
from app.data_intelligence import DataSourceRegistry
from app.data_intelligence.schemas import DataAcquisitionPlan, RequiredDataSource, RetrievalLevel
from app.external_providers import ConfigurableHttpJsonProvider, ExternalProviderConfigLoader, ExternalProviderRegistry


def test_external_provider_loader_discovers_yaml_configs_without_secrets(tmp_path: Path) -> None:
    config_dir = tmp_path / "providers"
    config_dir.mkdir()
    (config_dir / "bilibili_hot.yaml").write_text(
        """
provider_id: bilibili_hot
display_name: B站热搜
domain: entertainment
source_type: hot_rank
description: 获取 B 站热搜榜
enabled: true
auth:
  type: none
request:
  method: GET
  url: https://v.api.aa1.cn/api/bilibili-rs/
response:
  items_path: data
  fields:
    title: title
    url: link
    source: "'Bilibili'"
    snippet: heat
""",
        encoding="utf-8",
    )

    configs = ExternalProviderConfigLoader(config_dir).load_all()

    assert [config.provider_id for config in configs] == ["bilibili_hot"]
    assert configs[0].auth.type == "none"
    assert configs[0].safe_dict()["auth"] == {"type": "none"}


def test_configurable_http_json_provider_maps_response_rows() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/api/bilibili-rs/"
        return httpx.Response(
            200,
            json={
                "data": [
                    {"title": "热门游戏视频", "heat": "120万", "link": "https://www.bilibili.com/hot/1"},
                ]
            },
        )

    config = ExternalProviderConfigLoader.from_dict(
        {
            "provider_id": "bilibili_hot",
            "display_name": "B站热搜",
            "domain": "entertainment",
            "source_type": "hot_rank",
            "auth": {"type": "none"},
            "request": {"method": "GET", "url": "https://v.api.aa1.cn/api/bilibili-rs/"},
            "response": {
                "items_path": "data",
                "fields": {
                    "title": "title",
                    "url": "link",
                    "source": "'Bilibili'",
                    "snippet": "heat",
                },
            },
        }
    )
    provider = ConfigurableHttpJsonProvider(config, transport=httpx.MockTransport(handler))

    result = asyncio.run(provider.fetch(query="当前 B 站热点", limit=5))

    assert result.provider_id == "bilibili_hot"
    assert result.rows == [
        {
            "title": "热门游戏视频",
            "url": "https://www.bilibili.com/hot/1",
            "source": "Bilibili",
            "snippet": "120万",
            "provider": "bilibili_hot",
        }
    ]


def test_configurable_http_json_provider_injects_auth_from_environment_without_exposing_secret(monkeypatch) -> None:
    monkeypatch.setenv("DATAAGENT_TEST_FINANCE_KEY", "secret-finance-key")

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["key"] == "secret-finance-key"
        assert request.url.params["id"] == "10004093"
        return httpx.Response(200, json={"data": [{"query": "AI财经", "url": "https://example.cn/finance"}]})

    config = ExternalProviderConfigLoader.from_dict(
        {
            "provider_id": "baidu_finance_rank",
            "display_name": "百度财经榜",
            "domain": "finance",
            "source_type": "hot_rank",
            "auth": {
                "type": "query",
                "params": {
                    "id": "10004093",
                    "key": {"env": "DATAAGENT_TEST_FINANCE_KEY"},
                },
            },
            "request": {"method": "GET", "url": "https://cn.apihz.cn/api/xinwen/baiducj.php"},
            "response": {
                "items_path": "data",
                "fields": {"title": "query", "url": "url", "source": "'百度财经榜'"},
            },
        }
    )
    provider = ConfigurableHttpJsonProvider(config, transport=httpx.MockTransport(handler))

    result = asyncio.run(provider.fetch(query="AI财经"))

    assert result.rows[0]["title"] == "AI财经"
    assert "secret-finance-key" not in str(config.safe_dict())


def test_external_http_json_connector_is_registered_and_returns_dataframe() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["daxue"] == "武汉大学"
        return httpx.Response(
            200,
            json={
                "data": [
                    {
                        "name": "武汉大学",
                        "address": "湖北省武汉市",
                        "intro": "综合性大学",
                    }
                ]
            },
        )

    candidate = DataSourceCandidate(
        source_id="university_info",
        name="大学信息",
        source_type="education_api",
        connector_type="external_http_json",
        config={
            "provider": {
                "provider_id": "university_info",
                "display_name": "大学信息",
                "domain": "education",
                "source_type": "entity_lookup",
                "auth": {"type": "none"},
                "request": {
                    "method": "GET",
                    "url": "https://api.52vmy.cn/api/query/daxue",
                    "query_params": {"daxue": "{{parameters.university}}"},
                },
                "response": {
                    "items_path": "data",
                    "fields": {
                        "title": "name",
                        "url": "'https://api.52vmy.cn/api/query/daxue'",
                        "source": "'大学信息'",
                        "snippet": "intro",
                        "address": "address",
                    },
                },
            },
            "_http_transport": httpx.MockTransport(handler),
        },
    )
    layer = DataConnectorLayer(DataConnectorRegistry.with_default_connectors())

    result = asyncio.run(
        layer.retrieve(
            candidate,
            DataRetrievalRequest(query="查询武汉大学", parameters={"university": "武汉大学"}),
        )
    )

    assert result.connector_type == "external_http_json"
    assert result.row_count == 1
    assert result.frame.iloc[0]["title"] == "武汉大学"
    assert result.frame.iloc[0]["provider"] == "university_info"


def test_external_provider_registry_filters_by_domain_and_source_type(tmp_path: Path) -> None:
    config_dir = tmp_path / "providers"
    config_dir.mkdir()
    (config_dir / "finance.yaml").write_text(
        """
provider_id: baidu_finance_rank
display_name: 百度财经榜
domain: finance
source_type: hot_rank
enabled: true
auth:
  type: none
request:
  method: GET
  url: https://example.cn/finance
response:
  items_path: data
  fields:
    title: title
""",
        encoding="utf-8",
    )
    (config_dir / "education.yaml").write_text(
        """
provider_id: university_info
display_name: 大学信息
domain: education
source_type: entity_lookup
enabled: true
auth:
  type: none
request:
  method: GET
  url: https://example.cn/university
response:
  items_path: data
  fields:
    title: name
""",
        encoding="utf-8",
    )

    registry = ExternalProviderRegistry.from_directory(config_dir)

    assert [provider.provider_id for provider in registry.list(domain="finance")] == ["baidu_finance_rank"]
    assert [provider.provider_id for provider in registry.list(source_type="entity_lookup")] == ["university_info"]


def test_data_intelligence_registry_exposes_external_provider_candidates(tmp_path: Path) -> None:
    config_dir = tmp_path / "providers"
    config_dir.mkdir()
    (config_dir / "finance.yaml").write_text(
        """
provider_id: baidu_finance_rank
display_name: 百度财经榜
domain: finance
source_type: hot_rank
enabled: true
auth:
  type: none
request:
  method: GET
  url: https://example.cn/finance
response:
  items_path: data
  fields:
    title: title
""",
        encoding="utf-8",
    )
    plan = DataAcquisitionPlan(
        question="分析财经热点",
        domain="finance",
        intent="trend_analysis",
        analysis_skills=["trend"],
        required_sources=[RequiredDataSource(RetrievalLevel.DOMAIN, "hot_rank", "market_events")],
        requires_citations=True,
    )

    candidates = DataSourceRegistry(external_provider_registry=ExternalProviderRegistry.from_directory(config_dir)).list_candidates(plan=plan)

    assert len(candidates) == 1
    assert candidates[0].source_id == "external:baidu_finance_rank"
    assert candidates[0].connector_type == "external_http_json"
    assert candidates[0].config["provider"]["provider_id"] == "baidu_finance_rank"
