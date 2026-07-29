import asyncio
import json

import httpx
import pytest

from app.data.connectors import DataRetrievalRequest, DataSourceCandidate, DataConnectorRegistry
from app.data.connectors.news_search import NewsSearchConnector
from app.data.connectors.online_schemas import OnlineSearchRequest, OnlineSearchResponse, OnlineSearchResult
from app.data.connectors.search_providers import (
    AlapiHotRankProvider,
    BaiduQianfanSearchProvider,
    BraveSearchProvider,
    SearchProviderConfig,
    SearchProviderRouter,
    TavilySearchProvider,
    TianApiHotRankProvider,
)
from app.data.connectors.web_search import WebSearchConnector


def test_online_search_request_normalizes_limit_and_freshness() -> None:
    request = OnlineSearchRequest(query="当下比较火热的游戏", limit=100, freshness_days=365)

    assert request.query == "当下比较火热的游戏"
    assert request.limit == 10
    assert request.freshness_days == 90
    assert request.require_citations is True


def test_online_search_result_serializes_source_metadata() -> None:
    result = OnlineSearchResult(
        title="游戏热度榜",
        url="https://example.com/games",
        source="example.com",
        snippet="近期多款游戏热度上升",
        published_at="2026-07-25",
        credibility_score=0.82,
    )

    assert result.to_dict() == {
        "title": "游戏热度榜",
        "url": "https://example.com/games",
        "source": "example.com",
        "snippet": "近期多款游戏热度上升",
        "published_at": "2026-07-25",
        "credibility_score": 0.82,
    }


def test_web_search_connector_exposes_schema_and_requires_real_provider() -> None:
    candidate = DataSourceCandidate(
        source_id="online_search_default",
        name="Online Search",
        source_type="web_search",
        connector_type="web_search",
        config={"max_results": 5, "freshness_days": 7},
    )
    connector = WebSearchConnector(candidate)

    schema = asyncio.run(connector.inspect_schema())

    assert schema.tables[0].name == "online_search_results"
    assert {"title", "url", "source", "snippet", "published_at", "credibility_score"} <= set(schema.tables[0].column_names())
    with pytest.raises(NotImplementedError, match="web_search connector requires a configured provider"):
        asyncio.run(connector.retrieve(DataRetrievalRequest(query="当下比较火热的游戏", limit=20)))


def test_news_search_connector_exposes_news_schema_and_requires_real_provider() -> None:
    candidate = DataSourceCandidate(
        source_id="news_search_default",
        name="News Search",
        source_type="news_search",
        connector_type="news_search",
        config={"max_results": 5, "freshness_days": 30},
    )
    connector = NewsSearchConnector(candidate)

    schema = asyncio.run(connector.inspect_schema())

    assert schema.tables[0].name == "news_search_results"
    assert {"title", "url", "source", "snippet", "published_at", "credibility_score"} <= set(schema.tables[0].column_names())
    with pytest.raises(NotImplementedError, match="news_search connector requires a configured provider"):
        asyncio.run(connector.retrieve(DataRetrievalRequest(query="游戏市场新闻", limit=20)))


def test_default_registry_creates_concrete_online_search_connectors() -> None:
    registry = DataConnectorRegistry.with_default_connectors()
    web_candidate = DataSourceCandidate(source_id="web", name="Web", source_type="web_search", connector_type="web_search")
    news_candidate = DataSourceCandidate(source_id="news", name="News", source_type="news_search", connector_type="news_search")

    assert isinstance(registry.create_connector(web_candidate), WebSearchConnector)
    assert isinstance(registry.create_connector(news_candidate), NewsSearchConnector)


def test_tavily_provider_normalizes_search_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/search"
        assert request.headers["authorization"] == "Bearer tavily-test-key"
        return httpx.Response(
            200,
            json={
                "results": [
                    {
                        "title": "热门游戏趋势",
                        "url": "https://example.com/game-trends",
                        "content": "多款游戏近期热度提升。",
                        "score": 0.91,
                        "published_date": "2026-07-25",
                    }
                ]
            },
        )

    provider = TavilySearchProvider(
        SearchProviderConfig(
            name="tavily",
            base_url="https://api.tavily.com",
            api_key="tavily-test-key",
            transport=httpx.MockTransport(handler),
        )
    )

    response = asyncio.run(provider.search(OnlineSearchRequest(query="当下比较火热的游戏")))

    assert response.provider == "tavily"
    assert response.results[0].title == "热门游戏趋势"
    assert response.results[0].source == "example.com"
    assert response.results[0].snippet == "多款游戏近期热度提升。"
    assert response.results[0].credibility_score == 0.91


def test_brave_provider_normalizes_web_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/res/v1/web/search"
        assert request.headers["x-subscription-token"] == "brave-test-key"
        return httpx.Response(
            200,
            json={
                "web": {
                    "results": [
                        {
                            "title": "Game ranking",
                            "url": "https://news.example.com/ranking",
                            "description": "Recent gaming market ranking.",
                            "age": "1 day ago",
                        }
                    ]
                }
            },
        )

    provider = BraveSearchProvider(
        SearchProviderConfig(
            name="brave",
            base_url="https://api.search.brave.com",
            api_key="brave-test-key",
            transport=httpx.MockTransport(handler),
        )
    )

    response = asyncio.run(provider.search(OnlineSearchRequest(query="popular games")))

    assert response.provider == "brave"
    assert response.results[0].title == "Game ranking"
    assert response.results[0].source == "news.example.com"
    assert response.results[0].snippet == "Recent gaming market ranking."


def test_baidu_qianfan_provider_normalizes_search_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v2/ai_search/web_search"
        assert request.headers["authorization"] == "Bearer baidu-test-key"
        assert json.loads(request.content)["messages"][0]["content"]
        return httpx.Response(
            200,
            json={
                "references": [
                    {
                        "title": "百度游戏热榜",
                        "url": "https://baijiahao.baidu.com/s?id=1",
                        "content": "近期热门游戏榜单变化。",
                        "date": "2026-07-25",
                        "site_name": "百度百家号",
                    }
                ],
                "summary": "近期热门游戏榜单变化。",
            },
        )

    provider = BaiduQianfanSearchProvider(
        SearchProviderConfig(
            name="baidu_qianfan",
            base_url="https://qianfan.baidubce.com",
            api_key="baidu-test-key",
            transport=httpx.MockTransport(handler),
        )
    )

    response = asyncio.run(provider.search(OnlineSearchRequest(query="热门游戏")))

    assert response.provider == "baidu_qianfan"
    assert response.results[0].title == "百度游戏热榜"
    assert response.results[0].source == "百度百家号"
    assert response.results[0].snippet == "近期热门游戏榜单变化。"


def test_tianapi_hot_rank_provider_normalizes_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/game/index"
        return httpx.Response(
            200,
            json={
                "code": 200,
                "result": {
                    "newslist": [
                        {
                            "title": "某游戏登顶热榜",
                            "url": "https://example.cn/hot-game",
                            "description": "热度上升",
                            "source": "百度热搜",
                        }
                    ]
                },
            },
        )

    provider = TianApiHotRankProvider(
        SearchProviderConfig(
            name="tianapi_hot_rank",
            base_url="https://apis.tianapi.com",
            api_key="tianapi-test-key",
            transport=httpx.MockTransport(handler),
        )
    )

    response = asyncio.run(provider.search(OnlineSearchRequest(query="游戏热榜")))

    assert response.provider == "tianapi_hot_rank"
    assert response.results[0].title == "某游戏登顶热榜"
    assert response.results[0].source == "百度热搜"
    assert response.results[0].credibility_score == 0.8


def test_alapi_hot_rank_provider_normalizes_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/tophub/get"
        return httpx.Response(
            200,
            json={
                "code": 200,
                "data": [
                    {
                        "title": "热门游戏话题",
                        "link": "https://example.cn/topic",
                        "desc": "全网讨论热度上升。",
                        "hot": "123456",
                    }
                ],
            },
        )

    provider = AlapiHotRankProvider(
        SearchProviderConfig(
            name="alapi_hot_rank",
            base_url="https://v2.alapi.cn",
            api_key="alapi-test-key",
            transport=httpx.MockTransport(handler),
        )
    )

    response = asyncio.run(provider.search(OnlineSearchRequest(query="游戏热榜")))

    assert response.provider == "alapi_hot_rank"
    assert response.results[0].title == "热门游戏话题"
    assert response.results[0].source == "example.cn"
    assert response.results[0].snippet == "全网讨论热度上升。"


def test_search_provider_router_prefers_hot_rank_for_chinese_hot_queries() -> None:
    router = SearchProviderRouter(
        {
            "tianapi_hot_rank_api_key": "tianapi-key",
            "baidu_qianfan_api_key": "baidu-key",
            "brave_api_key": "brave-key",
        }
    )

    provider = router.select_provider(OnlineSearchRequest(query="当下比较火热的游戏"))

    assert isinstance(provider, TianApiHotRankProvider)


def test_search_provider_router_uses_baidu_for_chinese_general_queries() -> None:
    router = SearchProviderRouter(
        {
            "baidu_qianfan_api_key": "baidu-key",
            "brave_api_key": "brave-key",
        }
    )

    provider = router.select_provider(OnlineSearchRequest(query="新能源汽车行业趋势"))

    assert isinstance(provider, BaiduQianfanSearchProvider)


def test_search_provider_router_accepts_frontend_baidu_search_key_name() -> None:
    router = SearchProviderRouter(
        {
            "baidu_qianfan_search_api_key": "baidu-key",
        }
    )

    providers = router.select_providers(OnlineSearchRequest(query="当前最火的游戏"))

    assert any(isinstance(provider, BaiduQianfanSearchProvider) for provider in providers)


def test_auto_search_skips_results_without_urls_when_citations_are_required(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeProvider:
        def __init__(self, response: OnlineSearchResponse) -> None:
            self.response = response

        async def search(self, _: OnlineSearchRequest) -> OnlineSearchResponse:
            return self.response

    no_citation_provider = FakeProvider(
        OnlineSearchResponse(
            query="当前最火的游戏",
            results=[
                OnlineSearchResult(
                    title="无引用热榜结果",
                    url="",
                    source="hot-rank",
                    snippet="只有标题，没有可核验来源。",
                )
            ],
            freshness_days=7,
            provider="tianapi_hot_rank",
        )
    )
    cited_provider = FakeProvider(
        OnlineSearchResponse(
            query="当前最火的游戏",
            results=[
                OnlineSearchResult(
                    title="可核验游戏趋势",
                    url="https://example.cn/games/trending",
                    source="example.cn",
                    snippet="包含真实来源链接。",
                )
            ],
            freshness_days=7,
            provider="baidu_qianfan",
        )
    )
    monkeypatch.setattr(
        SearchProviderRouter,
        "select_providers",
        lambda *_: [no_citation_provider, cited_provider],
    )
    connector = WebSearchConnector(
        DataSourceCandidate(
            source_id="online_search_default",
            name="Online Search",
            source_type="web_search",
            connector_type="web_search",
            config={
                "provider": "auto",
                "baidu_qianfan_api_key": "test-key",
                "require_citations": True,
            },
        )
    )

    result = asyncio.run(connector.retrieve(DataRetrievalRequest(query="当前最火的游戏", limit=5)))

    assert result.row_count == 1
    assert result.frame.iloc[0]["provider"] == "baidu_qianfan"
    assert result.frame.iloc[0]["url"] == "https://example.cn/games/trending"


def test_web_search_connector_uses_provider_router_to_return_dataframe() -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "code": 200,
                "result": {
                    "list": [
                        {
                            "title": "某游戏登顶热榜",
                            "url": "https://example.cn/hot-game",
                            "hotindex": "987654",
                            "source": "百度热搜",
                        }
                    ]
                },
            },
        )

    candidate = DataSourceCandidate(
        source_id="online_search_default",
        name="Online Search",
        source_type="web_search",
        connector_type="web_search",
        config={
            "provider": "auto",
            "tianapi_hot_rank_api_key": "tianapi-test-key",
            "base_url": "https://apis.tianapi.com",
            "_http_transport": httpx.MockTransport(handler),
        },
    )
    connector = WebSearchConnector(candidate)

    result = asyncio.run(connector.retrieve(DataRetrievalRequest(query="当下比较火热的游戏", limit=5)))

    assert result.source_id == "online_search_default"
    assert result.connector_type == "web_search"
    assert result.row_count == 1
    assert result.frame.iloc[0]["title"] == "某游戏登顶热榜"
    assert result.frame.iloc[0]["source"] == "百度热搜"
