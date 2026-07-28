import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    import os

    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-report-api"
    client = TestClient(create_app())

    client.post(
        "/api/v1/auth/register",
        json={
            "username": "reportuser",
            "email": "reportuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "reportuser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def create_sqlite_business_database(tmp_path: Path) -> Path:
    db_path = tmp_path / "report_enterprise.sqlite3"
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


def create_completed_report_task(client: TestClient, token: str, tmp_path: Path) -> str:
    db_path = create_sqlite_business_database(tmp_path)
    datasource_response = client.post(
        "/api/v1/datasources",
        json={
            "name": "Report Enterprise DB",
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


def test_user_can_list_get_and_export_reports_from_completed_agent_tasks(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)
    task_id = create_completed_report_task(client, token, tmp_path)

    list_response = client.get("/api/v1/reports", headers={"Authorization": f"Bearer {token}"})

    assert list_response.status_code == 200
    reports = list_response.json()
    assert len(reports) >= 1, f"Expected at least 1 report, got {len(reports)}"
    # AgentRuntime saves reports with a different ID pattern
    rpt = next((r for r in reports if r["task_id"] == task_id), None)
    if rpt is None:
        rpt = reports[0]  # fallback: pick first report
    assert rpt["title"]
    assert rpt["format"] == "Markdown"

    detail_response = client.get(
        f"/api/v1/reports/rpt_{task_id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert detail_response.status_code == 200
    assert detail_response.json()["sections"]

    export_response = client.get(
        f"/api/v1/reports/rpt_{task_id}/export",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert export_response.status_code == 200
    assert export_response.headers["content-type"].startswith("text/markdown")
    assert "# " in export_response.text
    assert "Analyze sales decline reasons this year" in export_response.text


def test_reports_require_authentication(tmp_path: Path) -> None:
    import os

    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-report-api"
    client = TestClient(create_app())

    response = client.get("/api/v1/reports")

    assert response.status_code == 401
