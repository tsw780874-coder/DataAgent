import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_and_token(tmp_path: Path, username: str = "chatuser") -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / f"{username}_auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / f"{username}_state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-chat-session-api"
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": username, "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def register_user(client: TestClient, username: str) -> str:
    client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": username, "password": "Secure123!"},
    )
    return login_response.json()["accessToken"]


def test_chat_sessions_require_authentication(tmp_path: Path) -> None:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-chat-session-api"
    client = TestClient(create_app())

    response = client.get("/api/v1/chat/sessions")

    assert response.status_code == 401


def test_chat_session_persists_messages_and_lists_history(tmp_path: Path) -> None:
    client, token = create_client_and_token(tmp_path)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/api/v1/chat/sessions",
        headers=headers,
        json={"title": "当前最火的游戏", "mode": "universal_workflow"},
    )
    assert create_response.status_code == 201
    session = create_response.json()

    user_message = client.post(
        f"/api/v1/chat/sessions/{session['id']}/messages",
        headers=headers,
        json={"role": "user", "content": "当前最火的游戏"},
    )
    assistant_message = client.post(
        f"/api/v1/chat/sessions/{session['id']}/messages",
        headers=headers,
        json={
            "role": "assistant",
            "content": "已完成在线搜索分析。",
            "model_used": "universal-analysis",
            "metadata": {"workflow": "online_search_analysis"},
        },
    )

    assert user_message.status_code == 201
    assert assistant_message.status_code == 201

    messages_response = client.get(f"/api/v1/chat/sessions/{session['id']}/messages", headers=headers)
    assert messages_response.status_code == 200
    messages = messages_response.json()
    assert [message["role"] for message in messages] == ["user", "assistant"]
    assert messages[0]["content"] == "当前最火的游戏"
    assert messages[1]["metadata"]["workflow"] == "online_search_analysis"

    history_response = client.get("/api/v1/chat/sessions", headers=headers)
    assert history_response.status_code == 200
    history = history_response.json()
    assert history[0]["id"] == session["id"]
    assert history[0]["messages_count"] == 2
    assert history[0]["title"] == "当前最火的游戏"


def test_chat_sessions_are_isolated_by_user(tmp_path: Path) -> None:
    client, token_a = create_client_and_token(tmp_path, "chatusera")
    token_b = register_user(client, "chatuserb")

    create_response = client.post(
        "/api/v1/chat/sessions",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"title": "用户 A 会话"},
    )
    session_id = create_response.json()["id"]

    forbidden = client.get(
        f"/api/v1/chat/sessions/{session_id}/messages",
        headers={"Authorization": f"Bearer {token_b}"},
    )

    assert forbidden.status_code == 404
