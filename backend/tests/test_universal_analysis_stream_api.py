import os
import sqlite3
from contextlib import closing
from pathlib import Path
from unittest import mock

from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def _client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-universal-stream-api"
    os.environ["DATAAGENT_EMBEDDING_PROVIDER"] = "deterministic"
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "streamuser",
            "email": "streamuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "streamuser", "password": "Secure123!"},
    )
    return client, login.json()["accessToken"]


def _create_sqlite_database(path: Path) -> None:
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL)")
        connection.executemany(
            "INSERT INTO sales_daily(date, revenue) VALUES (?, ?)",
            [("2026-01-01", 100.0), ("2026-01-02", 120.0)],
        )
        connection.commit()


def test_stream_serializes_structured_datasource_result(tmp_path: Path) -> None:
    client, token = _client_with_user(tmp_path)
    database_path = tmp_path / "enterprise-stream.db"
    _create_sqlite_database(database_path)
    datasource = client.post(
        "/api/v1/datasources",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Enterprise Stream SQLite",
            "type": "sqlite",
            "config": {"database_path": str(database_path)},
        },
    ).json()

    response = client.post(
        "/api/v1/universal-analysis/run/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question": "分析企业销售收入趋势",
            "datasource_id": datasource["id"],
            "sql": "SELECT date, revenue AS metric FROM sales_daily",
            "metric_column": "metric",
            "time_column": "date",
        },
    )

    assert response.status_code == 200
    assert "event: analysis_complete" in response.text
    assert "event: result" in response.text
    assert '"question": "分析企业销售收入趋势"' in response.text
    assert '"report": {' in response.text


def test_stream_converts_http_errors_to_sse_error_events(tmp_path: Path) -> None:
    client, token = _client_with_user(tmp_path)
    with mock.patch(
        "app.api.v1.universal_analysis._run_online_search_analysis",
        side_effect=HTTPException(status_code=501, detail="No retrievable data"),
    ):
        response = client.post(
            "/api/v1/universal-analysis/run/stream",
            headers={"Authorization": f"Bearer {token}"},
            json={"question": "当前热门游戏", "allow_online_search": True},
        )

    assert response.status_code == 200
    assert "event: error" in response.text
    assert '"message": "No retrievable data"' in response.text
