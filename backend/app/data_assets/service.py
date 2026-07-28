from __future__ import annotations

from pathlib import Path
from threading import RLock
from typing import Any

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.data_assets.scanner import DataAssetScanner
from app.data_assets.schemas import DataAssetImportRequest, DataAssetImportResult, DataAssetRecord
from app.data_assets.store import InMemoryDataAssetStore, SQLiteDataAssetStore
from app.data_layer.duckdb_engine import DuckDBOlapEngine
from app.security.sql import SqlPlanAuditor


DataAssetStore = InMemoryDataAssetStore | SQLiteDataAssetStore


class DataAssetService:
    def __init__(self, *, store: DataAssetStore | None = None, duckdb_engine: DuckDBOlapEngine | None = None) -> None:
        self._lock = RLock()
        self._store: DataAssetStore = store or InMemoryDataAssetStore()
        self._duckdb = duckdb_engine

    def _get_duckdb(self) -> DuckDBOlapEngine:
        if self._duckdb is not None:
            return self._duckdb
        settings = get_settings()
        db_path = settings.duckdb_path
        if db_path == ":memory:":
            db_path = str(Path(settings.app_state_database_path).parent / "duckdb_analytics.db")
        return DuckDBOlapEngine(database_path=db_path)

    def import_assets(self, request: DataAssetImportRequest) -> DataAssetImportResult:
        root = Path(request.source_path)
        if not root.exists():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Data asset source_path does not exist")
        assets = DataAssetScanner(root_path=root).scan(domains=request.domains)
        with self._lock:
            self._store.upsert_many(assets)
        return DataAssetImportResult(status="success", assets_found=len(assets), assets_imported=len(assets), assets=assets)

    def list_assets(self, *, domain: str | None = None) -> list[DataAssetRecord]:
        with self._lock:
            return self._store.list(domain=domain)

    def get_asset(self, dataset_id: str) -> DataAssetRecord:
        with self._lock:
            asset = self._store.get(dataset_id)
        if asset is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Data asset not found")
        return asset

    def execute_query(self, dataset_id: str, sql: str, *, max_limit: int = 1000) -> dict[str, Any]:
        """Execute a read-only SQL query against a registered CSV DataAsset via DuckDB.

        Returns ``{"columns": [...], "rows": [...], "row_count": N}``.
        """
        asset = self.get_asset(dataset_id)
        csv_path = asset.csv_path
        if not csv_path or not Path(csv_path).exists():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"CSV file not found: {csv_path}")

        engine = self._get_duckdb()
        view_name = f"asset_{dataset_id.replace('-', '_')}"

        # Register the CSV as a temporary DuckDB view
        engine.attach_csv(view_name=view_name, csv_path=csv_path)

        # Security audit before execution
        from app.data_analysis.schema import ColumnSchema, DataSourceSchema, TableSchema

        try:
            preview = engine.execute(f'SELECT * FROM "{view_name}" LIMIT 1')
            columns = [ColumnSchema(name=str(c), data_type=str(preview[c].dtype), nullable=True) for c in preview.columns]
        except Exception:
            columns = [ColumnSchema(name=str(col), data_type="string", nullable=True) for col in (asset.metadata.get("columns", []))]
            if not columns:
                columns = [ColumnSchema(name="_dummy", data_type="string", nullable=True)]

        schema = DataSourceSchema(
            tables=[TableSchema(name=view_name, columns=columns)],
        )
        auditor = SqlPlanAuditor()

        audit = auditor.audit(sql=sql, schema=schema, max_limit=max_limit)
        if not audit.allowed:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"SQL audit failed: {'; '.join(audit.violations)}")

        # Use auditor-sanitized SQL (LIMIT capped, etc.)
        result = engine.execute(audit.sanitized_sql)
        return {
            "columns": list(result.columns),
            "rows": result.to_dict(orient="records"),
            "row_count": len(result),
        }


_default_service: DataAssetService | None = None


def get_default_data_asset_service() -> DataAssetService:
    global _default_service
    if _default_service is None:
        settings = get_settings()
        _default_service = DataAssetService(store=SQLiteDataAssetStore(settings.app_state_database_path))
    return _default_service
