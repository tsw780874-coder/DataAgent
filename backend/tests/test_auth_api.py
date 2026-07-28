from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_test_client(tmp_path: Path) -> TestClient:
    get_settings.cache_clear()
    import os

    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-auth-api"
    os.environ["DATAAGENT_ACCESS_TOKEN_EXPIRE_MINUTES"] = "15"
    os.environ["DATAAGENT_REFRESH_TOKEN_EXPIRE_DAYS"] = "7"
    return TestClient(create_app())


def test_register_login_me_refresh_and_logout_flow(tmp_path: Path) -> None:
    client = create_test_client(tmp_path)

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "username": "analyst",
            "email": "analyst@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )

    assert register_response.status_code == 201
    assert register_response.json()["email"] == "analyst@example.com"
    assert register_response.json()["role"] == "USER"

    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "analyst@example.com", "password": "Secure123!"},
    )

    assert login_response.status_code == 200
    login_payload = login_response.json()
    assert login_payload["user"]["username"] == "analyst"
    assert login_payload["user"]["role"] == "USER"
    assert login_payload["accessToken"]
    assert login_payload["refreshToken"]

    me_response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login_payload['accessToken']}"},
    )

    assert me_response.status_code == 200
    assert me_response.json()["email"] == "analyst@example.com"

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refreshToken": login_payload["refreshToken"]},
    )

    assert refresh_response.status_code == 200
    assert refresh_response.json()["accessToken"]
    assert refresh_response.json()["refreshToken"]

    logout_response = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {refresh_response.json()['accessToken']}"},
    )

    assert logout_response.status_code == 204


def test_admin_bootstrap_creates_admin_when_configured(tmp_path: Path) -> None:
    import os

    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-auth-api"
    os.environ["DATAAGENT_BOOTSTRAP_ADMIN_USERNAME"] = "admin"
    os.environ["DATAAGENT_BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.com"
    os.environ["DATAAGENT_BOOTSTRAP_ADMIN_PASSWORD"] = "Admin123!"

    client = TestClient(create_app())

    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "admin", "password": "Admin123!"},
    )

    assert login_response.status_code == 200
    assert login_response.json()["user"]["role"] == "ADMIN"
