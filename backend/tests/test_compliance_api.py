import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_and_token(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-compliance-api"
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "complianceuser",
            "email": "complianceuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "complianceuser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def test_compliance_documents_can_be_listed_and_accepted(tmp_path: Path) -> None:
    client, token = create_client_and_token(tmp_path)
    headers = {"Authorization": f"Bearer {token}"}

    documents_response = client.get("/api/v1/compliance/documents", headers=headers)
    assert documents_response.status_code == 200
    documents = documents_response.json()
    assert {document["code"] for document in documents} >= {
        "terms_of_service",
        "privacy_policy",
        "ai_analysis_disclaimer",
        "data_security",
    }

    accept_response = client.post(
        f"/api/v1/compliance/documents/{documents[0]['id']}/accept",
        headers=headers,
    )
    assert accept_response.status_code == 201
    agreement = accept_response.json()
    assert agreement["document_id"] == documents[0]["id"]
    assert agreement["version"] == documents[0]["version"]

    agreements_response = client.get("/api/v1/compliance/my-agreements", headers=headers)
    assert agreements_response.status_code == 200
    assert agreements_response.json()[0]["document_id"] == documents[0]["id"]


def test_compliance_requires_authentication(tmp_path: Path) -> None:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-compliance-api"
    client = TestClient(create_app())

    response = client.get("/api/v1/compliance/documents")

    assert response.status_code == 401
