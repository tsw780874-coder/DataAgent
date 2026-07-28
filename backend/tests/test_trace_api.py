import os
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-trace-api"
    client = TestClient(create_app())

    client.post(
        "/api/v1/auth/register",
        json={
            "username": "traceuser",
            "email": "traceuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "traceuser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def create_sqlite_business_database(tmp_path: Path) -> Path:
    db_path = tmp_path / "trace_enterprise.sqlite3"
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute("CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL, orders INTEGER NOT NULL)")
        connection.executemany(
            "INSERT INTO sales_daily(date, revenue, orders) VALUES (?, ?, ?)",
            [
                ("2026-01-01", 200.0, 20),
                ("2026-01-02", 180.0, 18),
                ("2026-01-03", 120.0, 12),
                ("2026-01-04", 90.0, 9),
            ],
        )
        connection.commit()
    return db_path


def create_completed_agent_task(client: TestClient, token: str, tmp_path: Path) -> str:
    db_path = create_sqlite_business_database(tmp_path)
    datasource_response = client.post(
        "/api/v1/datasources",
        json={
            "name": "Trace Enterprise DB",
            "type": "sqlite",
            "config": {"database_path": str(db_path)},
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    datasource_id = datasource_response.json()["id"]

    task_response = client.post(
        "/api/v1/agent/tasks",
        json={
            "question": "Analyze sales decline reasons this year",
            "datasource_id": datasource_id,
            "domain": "enterprise_operations",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    return task_response.json()["id"]


def test_trace_api_returns_persisted_agent_task_trace(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)
    task_id = create_completed_agent_task(client, token, tmp_path)

    response = client.get(
        f"/api/v1/trace/{task_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    trace = response.json()
    assert trace["task_id"] == task_id
    assert trace["user_input"] == "Analyze sales decline reasons this year"
    assert trace["status"] in ("completed", "ok")  # AgentRuntime produces "completed"
    # New AgentRuntime path includes datasource info in the result
    task = client.get(f"/api/v1/agent/tasks/{task_id}", headers={"Authorization": f"Bearer {token}"}).json()
    assert task["result"]["confidence"] is not None


def test_trace_api_requires_authentication(tmp_path: Path) -> None:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-trace-api"
    client = TestClient(create_app())

    response = client.get("/api/v1/trace/missing")

    assert response.status_code == 401
