from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.data_assets import DataAssetImportRequest, DataAssetScanner, DataAssetService
from app.data_assets.store import SQLiteDataAssetStore
from app.main import create_app


def _write_dataset(root: Path, *, domain: str = "finance") -> Path:
    dataset_dir = root / "datasets" / domain
    dataset_dir.mkdir(parents=True, exist_ok=True)
    csv_path = dataset_dir / f"{domain}_sample_20260727.csv"
    csv_path.write_text("date,value\n2026-07-26,1.0\n", encoding="utf-8")
    csv_path.with_suffix(".metadata.json").write_text(
        f"""{{
  "dataset_id": "{domain}-sample-20260727",
  "title": "{domain.title()} Sample Dataset",
  "domain": "{domain}",
  "subdomain": "sample",
  "data_type": "structured",
  "format": "csv",
  "source": {{"name": "Official Source", "url": "https://example.org", "access_type": "open_data"}},
  "temporal": {{"coverage_start": "2026-07-26", "coverage_end": "2026-07-26"}},
  "schema_info": {{"row_count": 1, "column_count": 2}},
  "tags": ["sample", "{domain}"]
}}""",
        encoding="utf-8",
    )
    return csv_path


def test_data_asset_scanner_pairs_csv_with_metadata(tmp_path: Path) -> None:
    csv_path = _write_dataset(tmp_path, domain="finance")

    assets = DataAssetScanner(root_path=tmp_path).scan(domains=["finance"])

    assert len(assets) == 1
    assert assets[0].dataset_id == "finance-sample-20260727"
    assert assets[0].domain == "finance"
    assert assets[0].csv_path == str(csv_path)
    assert assets[0].source_url == "https://example.org"
    assert assets[0].row_count == 1


def test_data_asset_service_imports_registry_records_without_copying_files(tmp_path: Path) -> None:
    csv_path = _write_dataset(tmp_path, domain="gaming")
    service = DataAssetService()

    result = service.import_assets(DataAssetImportRequest(source_path=str(tmp_path), domains=["gaming"]))

    assert result.status == "success"
    assert result.assets_found == 1
    assert result.assets_imported == 1
    assert result.assets[0].csv_path == str(csv_path)
    assert Path(result.assets[0].csv_path).exists()


def test_data_asset_service_persists_registry_records_across_instances(tmp_path: Path) -> None:
    source_root = tmp_path / "DataSources"
    _write_dataset(source_root, domain="finance")
    database_path = str(tmp_path / "state.sqlite3")

    first_service = DataAssetService(store=SQLiteDataAssetStore(database_path))
    first_service.import_assets(DataAssetImportRequest(source_path=str(source_root), domains=["finance"]))

    second_service = DataAssetService(store=SQLiteDataAssetStore(database_path))
    assets = second_service.list_assets(domain="finance")

    assert len(assets) == 1
    assert assets[0].dataset_id == "finance-sample-20260727"
    assert assets[0].source_url == "https://example.org"


def _client_with_admin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    monkeypatch.setenv("DATAAGENT_AUTH_DATABASE_PATH", str(tmp_path / "auth.sqlite3"))
    monkeypatch.setenv("DATAAGENT_APP_STATE_DATABASE_PATH", str(tmp_path / "state.sqlite3"))
    monkeypatch.setenv("DATAAGENT_FILE_IMPORT_ALLOWED_ROOTS", str(tmp_path))
    monkeypatch.setenv("DATAAGENT_JWT_SECRET", "test-secret-for-data-asset-api")
    monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_USERNAME", "assetadmin")
    monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_EMAIL", "assetadmin@example.com")
    monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_PASSWORD", "Secure123!")
    client = TestClient(create_app())
    login = client.post("/api/v1/auth/login", json={"usernameOrEmail": "assetadmin", "password": "Secure123!"})
    return client, login.json()["accessToken"]


def test_data_asset_import_api_supports_admin_import(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    source_root = tmp_path / "DataSources"
    _write_dataset(source_root, domain="finance")
    client, token = _client_with_admin(tmp_path, monkeypatch)

    response = client.post(
        "/api/v1/data-assets/import",
        headers={"Authorization": f"Bearer {token}"},
        json={"source_path": str(source_root), "domains": ["finance"]},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "success"
    assert payload["assets_found"] == 1
    assert payload["assets"][0]["domain"] == "finance"


def test_data_asset_import_api_rejects_path_outside_allowed_roots(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outside_root = tmp_path.parent / f"{tmp_path.name}-outside-data-assets"
    _write_dataset(outside_root, domain="finance")
    client, token = _client_with_admin(tmp_path, monkeypatch)

    response = client.post(
        "/api/v1/data-assets/import",
        headers={"Authorization": f"Bearer {token}"},
        json={"source_path": str(outside_root), "domains": ["finance"]},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Data asset import path is outside allowed roots"


# ── T-06: DataAsset → DuckDB query endpoint ──────────────────────────────


def test_data_asset_query_executes_select(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T-06: POST /data-assets/{id}/query executes a SELECT against an imported CSV via DuckDB."""
    source_root = tmp_path / "DataSources"
    _write_dataset(source_root, domain="finance")
    client, token = _client_with_admin(tmp_path, monkeypatch)

    # Import the CSV asset
    import_resp = client.post(
        "/api/v1/data-assets/import",
        headers={"Authorization": f"Bearer {token}"},
        json={"source_path": str(source_root), "domains": ["finance"]},
    )
    assert import_resp.status_code == 200
    asset_id = import_resp.json()["assets"][0]["dataset_id"]

    # List assets to confirm it's registered
    list_resp = client.get("/api/v1/data-assets", headers={"Authorization": f"Bearer {token}"})
    assert list_resp.status_code == 200
    assert any(a["dataset_id"] == asset_id for a in list_resp.json())

    # Execute a SELECT query against the CSV via DuckDB
    query_resp = client.post(
        f"/api/v1/data-assets/{asset_id}/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"sql": f"SELECT date, value FROM asset_{asset_id.replace('-', '_')}"},
    )
    assert query_resp.status_code == 200, query_resp.text
    payload = query_resp.json()
    assert "columns" in payload
    assert "rows" in payload
    assert payload["row_count"] >= 1
    assert "date" in payload["columns"] or "value" in payload["columns"]


def test_data_asset_query_rejects_non_select(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T-06: Non-SELECT SQL is rejected by the DuckDB engine."""
    source_root = tmp_path / "DataSources"
    _write_dataset(source_root, domain="finance")
    client, token = _client_with_admin(tmp_path, monkeypatch)

    import_resp = client.post(
        "/api/v1/data-assets/import",
        headers={"Authorization": f"Bearer {token}"},
        json={"source_path": str(source_root), "domains": ["finance"]},
    )
    asset_id = import_resp.json()["assets"][0]["dataset_id"]

    query_resp = client.post(
        f"/api/v1/data-assets/{asset_id}/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"sql": "DELETE FROM whatever"},
    )
    assert query_resp.status_code == 422


def test_data_asset_query_nonexistent_asset(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T-06: Query against a non-existent dataset returns 404."""
    client, token = _client_with_admin(tmp_path, monkeypatch)

    query_resp = client.post(
        "/api/v1/data-assets/nonexistent-id/query",
        headers={"Authorization": f"Bearer {token}"},
        json={"sql": "SELECT 1"},
    )
    assert query_resp.status_code == 404
