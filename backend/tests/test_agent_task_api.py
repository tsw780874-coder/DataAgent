from pathlib import Path
import sqlite3
from contextlib import closing

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    import os

    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-agent-task-api"
    client = TestClient(create_app())

    client.post(
        "/api/v1/auth/register",
        json={
            "username": "agentuser",
            "email": "agentuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "agentuser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def create_sqlite_business_database(tmp_path: Path) -> Path:
    db_path = tmp_path / "enterprise_agent.sqlite3"
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute(
            "CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL, orders INTEGER NOT NULL)"
        )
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


def test_authenticated_user_can_create_and_read_agent_task(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    create_response = client.post(
        "/api/v1/agent/tasks",
        json={"question": "分析今年销售下降原因"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert create_response.status_code == 202
    created = create_response.json()
    assert created["id"].startswith("task_")
    assert created["question"] == "分析今年销售下降原因"
    assert created["status"] == "failed"
    assert "真实数据源" in created["error"]

    get_response = client.get(
        f"/api/v1/agent/tasks/{created['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert get_response.status_code == 200
    assert get_response.json()["id"] == created["id"]


def test_agent_task_events_are_available_as_sse(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)
    create_response = client.post(
        "/api/v1/agent/tasks",
        json={"question": "分析今年销售下降原因"},
        headers={"Authorization": f"Bearer {token}"},
    )
    task_id = create_response.json()["id"]

    with client.stream(
        "GET",
        f"/api/v1/agent/tasks/{task_id}/events",
        headers={"Authorization": f"Bearer {token}"},
    ) as response:
        body = "".join(response.iter_text())

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: queued" in body
    assert "event: failed" in body
    assert "真实数据源" in body


def test_agent_task_requires_authentication(tmp_path: Path) -> None:
    import os

    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-agent-task-api"
    client = TestClient(create_app())

    response = client.post("/api/v1/agent/tasks", json={"question": "分析今年销售下降原因"})

    assert response.status_code == 401


def test_agent_task_runs_real_analysis_when_datasource_id_is_provided(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)
    db_path = create_sqlite_business_database(tmp_path)
    datasource_response = client.post(
        "/api/v1/datasources",
        json={
            "name": "Agent Enterprise DB",
            "type": "sqlite",
            "config": {"database_path": str(db_path)},
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    datasource_id = datasource_response.json()["id"]

    create_response = client.post(
        "/api/v1/agent/tasks",
        json={
            "question": "Analyze sales decline reasons this year",
            "datasource_id": datasource_id,
            "domain": "enterprise_operations",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert create_response.status_code == 202
    task = create_response.json()
    assert task["status"] == "completed"
    assert task["datasource_id"] == datasource_id
    assert task["error"] is None
    assert task["result"]["row_count"] >= 1
    assert task["result"]["confidence"] is not None
    assert task["result"]["report_title"]

    with client.stream(
        "GET",
        f"/api/v1/agent/tasks/{task['id']}/events",
        headers={"Authorization": f"Bearer {token}"},
    ) as response:
        body = "".join(response.iter_text())

    assert response.status_code == 200
    for event_name in ["queued", "thinking", "planning", "completed"]:
        assert f"event: {event_name}" in body


def test_user_can_list_own_agent_tasks(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    first_response = client.post(
        "/api/v1/agent/tasks",
        json={"question": "First analysis without datasource"},
        headers={"Authorization": f"Bearer {token}"},
    )
    second_response = client.post(
        "/api/v1/agent/tasks",
        json={"question": "Second analysis without datasource"},
        headers={"Authorization": f"Bearer {token}"},
    )

    list_response = client.get(
        "/api/v1/agent/tasks",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert list_response.status_code == 200
    task_ids = [task["id"] for task in list_response.json()]
    assert second_response.json()["id"] in task_ids
    assert first_response.json()["id"] in task_ids
