import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_and_token(tmp_path: Path, username: str = "memoryuser") -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / f"{username}_auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / f"{username}_state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-memory-api"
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


def test_memory_items_can_be_created_listed_updated_and_deleted(tmp_path: Path) -> None:
    client, token = create_client_and_token(tmp_path)
    headers = {"Authorization": f"Bearer {token}"}

    create_response = client.post(
        "/api/v1/memory",
        headers=headers,
        json={
            "key": "preferred_language",
            "value": "中文",
            "category": "User Preference",
            "source": "profile",
            "confidence": 0.9,
        },
    )
    assert create_response.status_code == 201
    memory = create_response.json()
    assert memory["key"] == "preferred_language"
    assert memory["enabled"] is True

    list_response = client.get("/api/v1/memory", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()[0]["value"] == "中文"

    update_response = client.patch(
        f"/api/v1/memory/{memory['id']}",
        headers=headers,
        json={"value": "简体中文", "enabled": False},
    )
    assert update_response.status_code == 200
    assert update_response.json()["value"] == "简体中文"
    assert update_response.json()["enabled"] is False

    delete_response = client.delete(f"/api/v1/memory/{memory['id']}", headers=headers)
    assert delete_response.status_code == 204

    assert client.get("/api/v1/memory", headers=headers).json() == []


def test_memory_items_are_isolated_by_user(tmp_path: Path) -> None:
    client, token_a = create_client_and_token(tmp_path, "memorya")
    token_b = register_user(client, "memoryb")

    create_response = client.post(
        "/api/v1/memory",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"key": "domain", "value": "gaming", "category": "Domain Fact"},
    )
    memory_id = create_response.json()["id"]

    forbidden = client.patch(
        f"/api/v1/memory/{memory_id}",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"value": "finance"},
    )

    assert forbidden.status_code == 404
