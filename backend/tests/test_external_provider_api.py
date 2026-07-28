from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    monkeypatch.setenv("DATAAGENT_AUTH_DATABASE_PATH", str(tmp_path / "auth.sqlite3"))
    monkeypatch.setenv("DATAAGENT_APP_STATE_DATABASE_PATH", str(tmp_path / "state.sqlite3"))
    monkeypatch.setenv("DATAAGENT_JWT_SECRET", "test-secret-for-external-provider-api")
    monkeypatch.setenv("DATAAGENT_EXTERNAL_PROVIDER_CONFIG_DIR", str(tmp_path / "providers"))
    provider_dir = tmp_path / "providers"
    provider_dir.mkdir()
    (provider_dir / "bilibili_hot.yaml").write_text(
        """
provider_id: bilibili_hot
display_name: B站热搜
domain: entertainment
source_type: hot_rank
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
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "externaluser",
            "email": "externaluser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "externaluser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def test_external_provider_api_lists_safe_provider_configs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    client, token = create_client_with_user(tmp_path, monkeypatch)

    response = client.get(
        "/api/v1/external-providers",
        headers={"Authorization": f"Bearer {token}"},
        params={"domain": "entertainment"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload[0]["provider_id"] == "bilibili_hot"
    assert payload[0]["display_name"] == "B站热搜"
    assert payload[0]["auth"] == {"type": "none"}


def test_external_provider_api_requires_authentication(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    create_client_with_user(tmp_path, monkeypatch)
    get_settings.cache_clear()
    client = TestClient(create_app())

    response = client.get("/api/v1/external-providers")

    assert response.status_code == 401
