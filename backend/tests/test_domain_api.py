import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-domain-api"
    client = TestClient(create_app())

    client.post(
        "/api/v1/auth/register",
        json={
            "username": "domainuser",
            "email": "domainuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "domainuser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def test_domain_api_lists_active_enterprise_and_future_plugins(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.get("/api/v1/domains", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    domains = response.json()
    names = {domain["name"] for domain in domains}
    assert {"enterprise", "finance", "technology", "gaming", "entertainment", "healthcare", "education"} <= names
    enterprise = next(domain for domain in domains if domain["name"] == "enterprise")
    assert enterprise["status"] == "active"
    assert enterprise["workflow_name"] == "enterprise_data_analysis"
    assert "schema.inspect" in enterprise["analysis_template"]["steps"]
    finance = next(domain for domain in domains if domain["name"] == "finance")
    assert finance["status"] == "active"
    assert "schema.inspect" in finance["analysis_template"]["steps"]


def test_domain_api_requires_authentication(tmp_path: Path) -> None:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-domain-api"
    client = TestClient(create_app())

    response = client.get("/api/v1/domains")

    assert response.status_code == 401
