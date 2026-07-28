import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-model-api"
    os.environ["DATAAGENT_DEEPSEEK_API_KEY"] = "configured-deepseek"
    os.environ["DATAAGENT_GROQ_API_KEY"] = ""
    os.environ["DATAAGENT_QWEN_API_KEY"] = "configured-qwen"
    os.environ["DATAAGENT_GLM_API_KEY"] = "configured-glm"
    client = TestClient(create_app())

    client.post(
        "/api/v1/auth/register",
        json={
            "username": "modeluser",
            "email": "modeluser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "modeluser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def test_model_catalog_exposes_real_project_models_without_secrets(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.get("/api/v1/models", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    payload = response.json()
    model_ids = {item["id"] for item in payload}
    assert model_ids == {"deepseek-v4-pro", "deepseek-v4-flash", "qwen3.6-flash", "glm-4.7-flash", "groq"}
    assert next(item for item in payload if item["id"] == "deepseek-v4-pro")["api_key_configured"] is True
    assert next(item for item in payload if item["id"] == "glm-4.7-flash")["api_key_configured"] is True
    assert next(item for item in payload if item["id"] == "groq")["api_key_configured"] is False
    assert "configured-deepseek" not in response.text
    assert "configured-qwen" not in response.text
    assert "configured-glm" not in response.text


def test_model_routes_match_router_policy(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.get("/api/v1/models/routes", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    routes = response.json()
    assert routes["simple"]["primary_model"] == "glm-4.7-flash"
    assert "groq" in routes["simple"]["fallback_models"]
    assert routes["normal_analysis"]["primary_model"] == "deepseek-v4-flash"
    assert routes["complex_reasoning"]["primary_model"] == "deepseek-v4-pro"


def test_model_health_reports_configuration_readiness(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.get("/api/v1/models/health", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    health = response.json()
    assert health["configured_models"] == 4
    assert health["missing_models"] == ["groq"]
    assert health["status"] == "degraded"


def test_model_catalog_requires_authentication(tmp_path: Path) -> None:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-model-api"
    client = TestClient(create_app())

    response = client.get("/api/v1/models")

    assert response.status_code == 401
