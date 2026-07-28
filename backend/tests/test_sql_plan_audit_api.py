import os
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client(tmp_path: Path) -> TestClient:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-sql-plan-audit-api"
    os.environ["DATAAGENT_BOOTSTRAP_ADMIN_USERNAME"] = "admin"
    os.environ["DATAAGENT_BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.com"
    os.environ["DATAAGENT_BOOTSTRAP_ADMIN_PASSWORD"] = "Admin123!"
    return TestClient(create_app())


def register_and_login(client: TestClient, *, username: str, email: str) -> str:
    client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": email,
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": username, "password": "Secure123!"},
    )
    assert login_response.status_code == 200
    return login_response.json()["accessToken"]


def login_admin(client: TestClient) -> str:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "admin", "password": "Admin123!"},
    )
    assert login_response.status_code == 200
    assert login_response.json()["user"]["role"] == "ADMIN"
    return login_response.json()["accessToken"]


def create_sales_database(path: Path) -> None:
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL)")
        conn.executemany(
            "INSERT INTO sales_daily(date, revenue) VALUES (?, ?)",
            [("2026-01-01", 100.0), ("2026-01-02", 120.0), ("2026-01-03", 150.0)],
        )
        conn.commit()


def create_audit(client: TestClient, *, token: str, db_path: Path, question: str) -> str:
    create_sales_database(db_path)
    datasource_response = client.post(
        "/api/v1/datasources",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": f"SQLite {db_path.stem}",
            "type": "sqlite",
            "config": {"database_path": str(db_path)},
        },
    )
    assert datasource_response.status_code == 201

    plan_response = client.post(
        "/api/v1/universal-analysis/sql-plan",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question": question,
            "datasource_id": datasource_response.json()["id"],
        },
    )
    assert plan_response.status_code == 200
    return plan_response.json()["audit_id"]


def test_sql_plan_audit_list_requires_authentication(tmp_path: Path) -> None:
    client = create_client(tmp_path)

    response = client.get("/api/v1/universal-analysis/sql-audits")

    assert response.status_code == 401


def test_user_lists_only_own_sql_plan_audits(tmp_path: Path) -> None:
    client = create_client(tmp_path)
    user_token = register_and_login(client, username="analyst_one", email="analyst1@example.com")
    other_token = register_and_login(client, username="analyst_two", email="analyst2@example.com")
    user_audit_id = create_audit(client, token=user_token, db_path=tmp_path / "user.db", question="Analyze sales trend")
    other_audit_id = create_audit(client, token=other_token, db_path=tmp_path / "other.db", question="Analyze revenue trend")

    response = client.get(
        "/api/v1/universal-analysis/sql-audits",
        headers={"Authorization": f"Bearer {user_token}"},
    )

    assert response.status_code == 200
    audit_ids = {item["id"] for item in response.json()}
    assert user_audit_id in audit_ids
    assert other_audit_id not in audit_ids


def test_admin_lists_all_sql_plan_audits(tmp_path: Path) -> None:
    client = create_client(tmp_path)
    user_token = register_and_login(client, username="analyst_one", email="analyst1@example.com")
    other_token = register_and_login(client, username="analyst_two", email="analyst2@example.com")
    admin_token = login_admin(client)
    user_audit_id = create_audit(client, token=user_token, db_path=tmp_path / "user.db", question="Analyze sales trend")
    other_audit_id = create_audit(client, token=other_token, db_path=tmp_path / "other.db", question="Analyze revenue trend")

    response = client.get(
        "/api/v1/universal-analysis/sql-audits",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 200
    audit_ids = {item["id"] for item in response.json()}
    assert {user_audit_id, other_audit_id} <= audit_ids


def test_user_can_get_own_sql_plan_audit_but_not_other_users_audit(tmp_path: Path) -> None:
    client = create_client(tmp_path)
    user_token = register_and_login(client, username="analyst_one", email="analyst1@example.com")
    other_token = register_and_login(client, username="analyst_two", email="analyst2@example.com")
    admin_token = login_admin(client)
    user_audit_id = create_audit(client, token=user_token, db_path=tmp_path / "user.db", question="Analyze sales trend")
    other_audit_id = create_audit(client, token=other_token, db_path=tmp_path / "other.db", question="Analyze revenue trend")

    own_response = client.get(
        f"/api/v1/universal-analysis/sql-audits/{user_audit_id}",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    forbidden_response = client.get(
        f"/api/v1/universal-analysis/sql-audits/{other_audit_id}",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    admin_response = client.get(
        f"/api/v1/universal-analysis/sql-audits/{other_audit_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert own_response.status_code == 200
    assert own_response.json()["id"] == user_audit_id
    assert own_response.json()["audit"]["allowed"] is True
    assert forbidden_response.status_code == 404
    assert admin_response.status_code == 200
    assert admin_response.json()["id"] == other_audit_id
