import asyncio

import httpx

from app.data.connectors import DataRetrievalRequest, DataSourceCandidate
from app.data.connectors.web_search import WebSearchConnector


def test_web_search_connector_auto_falls_back_when_hot_rank_returns_empty() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/networkhot/index":
            return httpx.Response(200, json={"code": 200, "result": {"list": []}})
        if request.url.path == "/api/tophub/get":
            return httpx.Response(
                200,
                json={
                    "code": 200,
                    "data": [
                        {
                            "title": "当前热门游戏榜",
                            "link": "https://example.cn/hot-games",
                            "desc": "多款游戏讨论热度上升。",
                            "hot": "999999",
                        }
                    ],
                },
            )
        return httpx.Response(404, json={"error": "unexpected endpoint"})

    candidate = DataSourceCandidate(
        source_id="online_search_default",
        name="Online Search",
        source_type="web_search",
        connector_type="web_search",
        config={
            "provider": "auto",
            "tianapi_hot_rank_api_key": "tianapi-test-key",
            "alapi_hot_rank_api_key": "alapi-test-key",
            "_http_transport": httpx.MockTransport(handler),
        },
    )
    connector = WebSearchConnector(candidate)

    result = asyncio.run(connector.retrieve(DataRetrievalRequest(query="当前最火的游戏", limit=5)))

    assert result.row_count == 1
    assert result.frame.iloc[0]["title"] == "当前热门游戏榜"
    assert result.frame.iloc[0]["provider"] == "alapi_hot_rank"
