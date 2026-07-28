import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-user-settings-api"
    os.environ["DATAAGENT_DEEPSEEK_API_KEY"] = "configured-deepseek"
    os.environ["DATAAGENT_QWEN_API_KEY"] = "configured-qwen"
    os.environ["DATAAGENT_GROQ_API_KEY"] = "configured-groq"
    os.environ["DATAAGENT_GLM_API_KEY"] = "configured-glm"
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "settingsuser",
            "email": "settingsuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "settingsuser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def test_user_preferences_can_be_saved_and_loaded(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.put(
        "/api/v1/users/me/preferences",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "language": "en-US",
            "theme": "dark",
            "default_model": "deepseek-v4-pro",
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "language": "en-US",
        "theme": "dark",
        "default_model": "deepseek-v4-pro",
    }

    loaded = client.get("/api/v1/users/me/preferences", headers={"Authorization": f"Bearer {token}"})
    assert loaded.status_code == 200
    assert loaded.json()["language"] == "en-US"
    assert loaded.json()["theme"] == "dark"
    assert loaded.json()["default_model"] == "deepseek-v4-pro"


def test_user_profile_can_update_display_name_and_email(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.patch(
        "/api/v1/users/me/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={"displayName": "数据分析负责人", "email": "owner@example.com"},
    )

    assert response.status_code == 200
    assert response.json()["displayName"] == "数据分析负责人"
    assert response.json()["email"] == "owner@example.com"

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["displayName"] == "数据分析负责人"
    assert me.json()["email"] == "owner@example.com"


def test_change_password_requires_current_password_and_revokes_old_login_password(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    wrong = client.post(
        "/api/v1/users/me/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": "Wrong123!", "new_password": "NewSecure123!", "confirm_password": "NewSecure123!"},
    )
    assert wrong.status_code == 400

    response = client.post(
        "/api/v1/users/me/change-password",
        headers={"Authorization": f"Bearer {token}"},
        json={"current_password": "Secure123!", "new_password": "NewSecure123!", "confirm_password": "NewSecure123!"},
    )
    assert response.status_code == 204

    old_login = client.post("/api/v1/auth/login", json={"usernameOrEmail": "settingsuser", "password": "Secure123!"})
    assert old_login.status_code == 401
    new_login = client.post("/api/v1/auth/login", json={"usernameOrEmail": "settingsuser", "password": "NewSecure123!"})
    assert new_login.status_code == 200


def test_model_default_can_override_routes_for_current_user(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    save = client.put(
        "/api/v1/models/default",
        headers={"Authorization": f"Bearer {token}"},
        json={"default_model": "glm-4.7-flash"},
    )
    assert save.status_code == 200
    assert save.json()["default_model"] == "glm-4.7-flash"

    current = client.get("/api/v1/models/default", headers={"Authorization": f"Bearer {token}"})
    assert current.status_code == 200
    assert current.json()["default_model"] == "glm-4.7-flash"

    routes = client.get("/api/v1/models/routes", headers={"Authorization": f"Bearer {token}"}).json()
    assert routes["simple"]["primary_model"] == "glm-4.7-flash"
    assert routes["normal_analysis"]["primary_model"] == "glm-4.7-flash"
    assert routes["complex_reasoning"]["primary_model"] == "glm-4.7-flash"
    assert routes["simple"]["manual_override"] is True
