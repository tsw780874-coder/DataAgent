import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path, *, username: str = "datauser") -> tuple[TestClient, str]:
    import os

    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / f"{username}_auth.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-datasource-api"
    client = TestClient(create_app())

    client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": username, "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def create_sqlite_business_database(tmp_path: Path) -> Path:
    db_path = tmp_path / "enterprise.sqlite3"
    with closing(sqlite3.connect(db_path)) as connection:
        connection.execute(
            "CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL, orders INTEGER NOT NULL)"
        )
        connection.executemany(
            "INSERT INTO sales_daily(date, revenue, orders) VALUES (?, ?, ?)",
            [
                ("2026-01-01", 1200.0, 12),
                ("2026-01-02", 1100.0, 11),
            ],
        )
        connection.commit()
    return db_path


def test_user_can_create_list_test_schema_and_sample_sqlite_datasource(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)
    db_path = create_sqlite_business_database(tmp_path)

    create_response = client.post(
        "/api/v1/datasources",
        json={
            "name": "企业经营 SQLite",
            "type": "sqlite",
            "config": {"database_path": str(db_path)},
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert create_response.status_code == 201
    datasource = create_response.json()
    assert datasource["id"].startswith("ds_")
    assert datasource["name"] == "企业经营 SQLite"
    assert datasource["type"] == "sqlite"
    assert datasource["owner_user_id"]
    assert "database_path" in datasource["config_summary"]
    assert "config" not in datasource

    list_response = client.get("/api/v1/datasources", headers={"Authorization": f"Bearer {token}"})

    assert list_response.status_code == 200
    assert any(item["id"] == datasource["id"] for item in list_response.json())

    test_response = client.post(
        f"/api/v1/datasources/{datasource['id']}/test",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert test_response.status_code == 200
    assert test_response.json()["ok"] is True
    assert test_response.json()["table_count"] == 1

    schema_response = client.get(
        f"/api/v1/datasources/{datasource['id']}/schema",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert schema_response.status_code == 200
    schema = schema_response.json()
    assert schema["tables"][0]["name"] == "sales_daily"
    assert {column["name"] for column in schema["tables"][0]["columns"]} == {"date", "revenue", "orders"}

    sample_response = client.get(
        f"/api/v1/datasources/{datasource['id']}/sample",
        params={"table": "sales_daily", "limit": 2},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert sample_response.status_code == 200
    sample = sample_response.json()
    assert sample["row_count"] == 2
    assert sample["rows"][0]["revenue"] == 1200.0


def test_datasource_api_requires_authentication(tmp_path: Path) -> None:
    import os

    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-datasource-api"
    client = TestClient(create_app())

    response = client.get("/api/v1/datasources")

    assert response.status_code == 401


def test_user_cannot_access_another_users_datasource(tmp_path: Path) -> None:
    db_path = create_sqlite_business_database(tmp_path)
    client_a, token_a = create_client_with_user(tmp_path, username="owner")
    create_response = client_a.post(
        "/api/v1/datasources",
        json={
            "name": "Owner DB",
            "type": "sqlite",
            "config": {"database_path": str(db_path)},
        },
        headers={"Authorization": f"Bearer {token_a}"},
    )
    datasource_id = create_response.json()["id"]

    client_b, token_b = create_client_with_user(tmp_path, username="viewer")
    response = client_b.get(
        f"/api/v1/datasources/{datasource_id}/schema",
        headers={"Authorization": f"Bearer {token_b}"},
    )

    assert response.status_code == 404
