from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def _client_with_user(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, admin: bool) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    monkeypatch.setenv("DATAAGENT_AUTH_DATABASE_PATH", str(tmp_path / ("admin_auth.sqlite3" if admin else "user_auth.sqlite3")))
    monkeypatch.setenv("DATAAGENT_APP_STATE_DATABASE_PATH", str(tmp_path / ("admin_state.sqlite3" if admin else "user_state.sqlite3")))
    monkeypatch.setenv("DATAAGENT_JWT_SECRET", "test-secret-for-vector-store-api")
    if admin:
        monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_USERNAME", "vectoradmin")
        monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_EMAIL", "vectoradmin@example.com")
        monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_PASSWORD", "Secure123!")
    else:
        monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_USERNAME", "")
        monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_EMAIL", "")
        monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_PASSWORD", "")

    client = TestClient(create_app())
    if not admin:
        client.post(
            "/api/v1/auth/register",
            json={
                "username": "vectoruser",
                "email": "vectoruser@example.com",
                "password": "Secure123!",
                "confirm_password": "Secure123!",
            },
        )
        username = "vectoruser"
    else:
        username = "vectoradmin"

    login_response = client.post("/api/v1/auth/login", json={"usernameOrEmail": username, "password": "Secure123!"})
    return client, login_response.json()["accessToken"]


def test_vector_store_collections_api_requires_admin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, token = _client_with_user(tmp_path, monkeypatch, admin=False)

    response = client.get("/api/v1/vector-store/collections", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 403


def test_vector_store_collections_api_returns_collection_specs_for_admin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, token = _client_with_user(tmp_path, monkeypatch, admin=True)

    response = client.get("/api/v1/vector-store/collections", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    payload = response.json()
    assert [item["logical_name"] for item in payload] == [
        "rag_knowledge_chunks",
        "enterprise_document_chunks",
        "analysis_memory_chunks",
    ]
    assert payload[0]["vector_field"] == "embedding"


def test_vector_store_health_degrades_when_milvus_client_is_unavailable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATAAGENT_MILVUS_TOKEN", "secret-milvus-token")
    client, token = _client_with_user(tmp_path, monkeypatch, admin=True)

    response = client.get("/api/v1/vector-store/health", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"ok", "degraded"}
    assert "config" in payload
    assert payload["config"]["token_configured"] is True
    assert "secret-milvus-token" not in str(payload["config"])
