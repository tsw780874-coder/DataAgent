from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def test_frontend_origin_is_allowed_by_cors(monkeypatch) -> None:
    get_settings.cache_clear()
    monkeypatch.setenv("DATAAGENT_CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")

    client = TestClient(create_app())

    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
