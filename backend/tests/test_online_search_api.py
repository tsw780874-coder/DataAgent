import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def clear_search_env() -> None:
    for key in (
        "DATAAGENT_TAVILY_API_KEY",
        "DATAAGENT_BRAVE_SEARCH_API_KEY",
        "DATAAGENT_BAIDU_QIANFAN_SEARCH_API_KEY",
        "DATAAGENT_TIANAPI_HOT_RANK_API_KEY",
        "DATAAGENT_ALAPI_HOT_RANK_API_KEY",
    ):
        os.environ[key] = ""


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    clear_search_env()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-online-search-api"
    os.environ["DATAAGENT_ONLINE_SEARCH_PROVIDER"] = "auto"
    os.environ["DATAAGENT_ALLOW_MOCK_TRANSPORT"] = "true"
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "searchuser",
            "email": "searchuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "searchuser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def test_online_search_config_requires_authentication(tmp_path: Path) -> None:
    get_settings.cache_clear()
    clear_search_env()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-online-search-api"
    client = TestClient(create_app())

    response = client.get("/api/v1/online-search/config")

    assert response.status_code == 401


def test_online_search_config_can_be_saved_without_echoing_secret(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.put(
        "/api/v1/online-search/config",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "enabled": True,
            "provider": "auto",
            "tianapi_hot_rank_api_key": "fake-tianapi-key",
            "brave_search_api_key": "fake-brave-key",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["enabled"] is True
    assert payload["provider"] == "auto"
    assert payload["configured_providers"]["tianapi_hot_rank"] is True
    assert payload["configured_providers"]["brave"] is True
    assert "fake-tianapi-key" not in str(payload)
    assert "fake-brave-key" not in str(payload)


def test_online_search_config_is_enabled_by_default_when_env_provider_exists(tmp_path: Path) -> None:
    get_settings.cache_clear()
    clear_search_env()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-online-search-api"
    os.environ["DATAAGENT_ONLINE_SEARCH_PROVIDER"] = "auto"
    os.environ["DATAAGENT_TIANAPI_HOT_RANK_API_KEY"] = "env-tianapi-key"
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "envsearchuser",
            "email": "envsearchuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "envsearchuser", "password": "Secure123!"},
    )

    response = client.get(
        "/api/v1/online-search/config",
        headers={"Authorization": f"Bearer {login_response.json()['accessToken']}"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["enabled"] is True
    assert payload["configured_providers"]["tianapi_hot_rank"] is True


def test_online_search_test_connection_uses_supplied_config_and_writes_log(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.post(
        "/api/v1/online-search/test",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "query": "当下比较火热的游戏",
            "provider": "tianapi_hot_rank",
            "api_key": "fake-test-key",
            "_mock_response": {
                "result": {
                    "list": [
                        {
                            "title": "热门游戏榜",
                            "url": "https://example.com/games",
                            "source": "example",
                            "digest": "多款游戏热度上升",
                        }
                    ]
                }
            },
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["provider"] == "tianapi_hot_rank"
    assert payload["result_count"] == 1

    logs_response = client.get("/api/v1/online-search/logs", headers={"Authorization": f"Bearer {token}"})
    assert logs_response.status_code == 200
    logs = logs_response.json()
    assert logs[0]["provider"] == "tianapi_hot_rank"
    assert logs[0]["query"] == "当下比较火热的游戏"
    assert logs[0]["ok"] is True
    assert logs[0]["result_count"] == 1


def test_online_search_test_connection_treats_empty_results_as_not_ready(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.post(
        "/api/v1/online-search/test",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "query": "当下比较火热的游戏",
            "provider": "tianapi_hot_rank",
            "api_key": "fake-test-key",
            "_mock_response": {"code": 200, "result": {"list": []}},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is False
    assert payload["result_count"] == 0
    assert "未返回结果" in payload["message"]


def test_online_search_test_connection_reports_missing_provider(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.post(
        "/api/v1/online-search/test",
        headers={"Authorization": f"Bearer {token}"},
        json={"query": "AI 大模型发展趋势", "provider": "auto"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is False
    assert payload["result_count"] == 0
    assert "provider" in payload["message"].lower()


def test_mock_transport_rejected_when_disabled(tmp_path: Path) -> None:
    """T-03: mock_response must be rejected when allow_mock_transport=False."""
    get_settings.cache_clear()
    clear_search_env()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-mock-guard"
    os.environ["DATAAGENT_ONLINE_SEARCH_PROVIDER"] = "auto"
    os.environ["DATAAGENT_ALLOW_MOCK_TRANSPORT"] = "false"  # explicitly disabled

    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "mockguard",
            "email": "mockguard@test.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "mockguard", "password": "Secure123!"},
    )
    token = login_response.json()["accessToken"]

    response = client.post(
        "/api/v1/online-search/test",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "query": "test query",
            "provider": "auto",
            "_mock_response": {"result": {"list": []}},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is False
    assert "mock transport" in payload["message"].lower()
