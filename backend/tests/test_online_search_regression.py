import asyncio
import json
import os
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.data.connectors.online_schemas import OnlineSearchRequest
from app.data.connectors.search_providers import BaiduQianfanSearchProvider, SearchProviderConfig
from app.data.connectors.search_providers import FreeApiToutiaoHotProvider, TianApiHotRankProvider
from app.main import create_app


def clear_search_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in (
        "DATAAGENT_TAVILY_API_KEY",
        "DATAAGENT_BRAVE_SEARCH_API_KEY",
        "DATAAGENT_BAIDU_QIANFAN_SEARCH_API_KEY",
        "DATAAGENT_TIANAPI_HOT_RANK_API_KEY",
        "DATAAGENT_ALAPI_HOT_RANK_API_KEY",
    ):
        monkeypatch.setenv(key, "")


def create_client_with_user(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    clear_search_env(monkeypatch)
    monkeypatch.setenv("DATAAGENT_AUTH_DATABASE_PATH", str(tmp_path / "auth.sqlite3"))
    monkeypatch.setenv("DATAAGENT_APP_STATE_DATABASE_PATH", str(tmp_path / "state.sqlite3"))
    monkeypatch.setenv("DATAAGENT_JWT_SECRET", "test-secret-for-online-search-regression")
    monkeypatch.setenv("DATAAGENT_ONLINE_SEARCH_PROVIDER", "auto")
    monkeypatch.setenv("DATAAGENT_BAIDU_QIANFAN_SEARCH_API_KEY", "env-baidu-key")
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "searchregression",
            "email": "searchregression@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "searchregression", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def test_online_search_config_re_enables_when_env_provider_exists_after_saved_disabled(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, token = create_client_with_user(tmp_path, monkeypatch)

    saved = client.put(
        "/api/v1/online-search/config",
        headers={"Authorization": f"Bearer {token}"},
        json={"enabled": False, "provider": "auto"},
    )
    assert saved.status_code == 200

    response = client.get("/api/v1/online-search/config", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["enabled"] is True
    assert payload["configured_providers"]["baidu_qianfan"] is True


def test_baidu_qianfan_provider_uses_v2_web_search_endpoint() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v2/ai_search/web_search"
        assert request.headers["authorization"] == "Bearer baidu-test-key"
        assert json.loads(request.content)["messages"][0]["content"]
        return httpx.Response(
            200,
            json={
                "references": [
                    {
                        "title": "当前热门游戏榜单",
                        "url": "https://example.cn/hot-games",
                        "content": "多款游戏讨论热度上升。",
                        "site_name": "示例来源",
                    }
                ],
                "summary": "当前热门游戏集中在开放世界、竞技和二次元品类。",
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

    response = asyncio.run(provider.search(OnlineSearchRequest(query="当下好玩的游戏")))

    assert response.provider == "baidu_qianfan"
    assert response.results[0].title == "当前热门游戏榜单"
    assert response.results[0].url == "https://example.cn/hot-games"
    assert response.results[0].source == "示例来源"


def test_tianapi_provider_uses_game_news_endpoint_for_game_queries() -> None:
    seen_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_paths.append(request.url.path)
        assert request.url.path == "/game/index"
        assert request.url.params["key"] == "tianapi-test-key"
        assert request.url.params["word"] == "当下好玩的游戏"
        return httpx.Response(
            200,
            json={
                "code": 200,
                "result": {
                    "newslist": [
                        {
                            "title": "多款热门游戏近期热度上升",
                            "url": "https://example.cn/game-news",
                            "description": "新游上线和电竞赛事带动讨论。",
                            "source": "游戏资讯",
                            "ctime": "2026-07-26",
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

    response = asyncio.run(provider.search(OnlineSearchRequest(query="当下好玩的游戏")))

    assert seen_paths == ["/game/index"]
    assert response.results[0].title == "多款热门游戏近期热度上升"
    assert response.results[0].source == "游戏资讯"


def test_tianapi_provider_falls_back_to_toutiao_hot_when_network_hot_is_empty() -> None:
    seen_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_paths.append(request.url.path)
        if request.url.path == "/networkhot/index":
            return httpx.Response(200, json={"code": 200, "result": {"list": []}})
        if request.url.path == "/toutiaohot/index":
            return httpx.Response(
                200,
                json={
                    "code": 200,
                    "result": {
                        "list": [
                            {
                                "word": "某热门话题",
                                "hotindex": "5036779",
                            }
                        ]
                    },
                },
            )
        return httpx.Response(404, json={"error": "unexpected"})

    provider = TianApiHotRankProvider(
        SearchProviderConfig(
            name="tianapi_hot_rank",
            base_url="https://apis.tianapi.com",
            api_key="tianapi-test-key",
            transport=httpx.MockTransport(handler),
        )
    )

    response = asyncio.run(provider.search(OnlineSearchRequest(query="今日头条热点")))

    assert seen_paths == ["/networkhot/index", "/toutiaohot/index"]
    assert response.results[0].title == "某热门话题"


def test_freeapi_toutiao_hot_provider_requires_no_key_and_normalizes_results() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v2/toutiaohotnew"
        return httpx.Response(
            200,
            json={
                "code": 200,
                "msg": "success",
                "data": [
                    {
                        "name": "今日头条热点标题",
                        "url": "https://example.cn/toutiao-hot",
                    }
                ],
            },
        )

    provider = FreeApiToutiaoHotProvider(
        SearchProviderConfig(
            name="freeapi_toutiao_hot",
            base_url="https://tenapi.cn",
            api_key="",
            transport=httpx.MockTransport(handler),
        )
    )

    response = asyncio.run(provider.search(OnlineSearchRequest(query="今日头条热点")))

    assert response.provider == "freeapi_toutiao_hot"
    assert response.results[0].title == "今日头条热点标题"
    assert response.results[0].url == "https://example.cn/toutiao-hot"
