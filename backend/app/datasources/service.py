from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, status

from app.data_analysis.datasource import SQLiteDataSource
from app.data_analysis.schema import DataSourceSchema
from app.data_layer.sampler import DataSampler
from app.datasources.schemas import (
    CreateDataSourceRequest,
    DataSourceRecord,
    DataSourceSampleRead,
    DataSourceTestResult,
    DataSourceType,
)
from app.datasources.store import InMemoryDataSourceStore


class DataSourceService:
    def __init__(self, *, store: InMemoryDataSourceStore) -> None:
        self._store = store

    def create(self, *, owner_user_id: str, request: CreateDataSourceRequest) -> DataSourceRecord:
        self._validate_config(request.type, request.config)
        record = DataSourceRecord(
            id=f"ds_{uuid4().hex}",
            name=request.name.strip(),
            type=request.type,
            owner_user_id=owner_user_id,
            config=dict(request.config),
        )
        self._store.save(record)
        return record

    def list_for_user(self, *, user_id: str, is_admin: bool) -> list[DataSourceRecord]:
        return self._store.list_for_user(user_id, include_all=is_admin)

    def get(self, *, datasource_id: str, user_id: str, is_admin: bool) -> DataSourceRecord:
        record = self._store.get(datasource_id)
        if record is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Datasource not found")
        if not is_admin and record.owner_user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Datasource not found")
        return record

    async def test_connection(self, *, datasource_id: str, user_id: str, is_admin: bool) -> DataSourceTestResult:
        record = self.get(datasource_id=datasource_id, user_id=user_id, is_admin=is_admin)
        datasource = self._to_runtime_datasource(record)
        schema = await datasource.inspect_schema()
        return DataSourceTestResult(ok=True, message="数据源连接正常", table_count=len(schema.tables))

    async def inspect_schema(self, *, datasource_id: str, user_id: str, is_admin: bool) -> DataSourceSchema:
        record = self.get(datasource_id=datasource_id, user_id=user_id, is_admin=is_admin)
        datasource = self._to_runtime_datasource(record)
        return await datasource.inspect_schema()

    async def sample_table(
        self,
        *,
        datasource_id: str,
        table_name: str,
        limit: int,
        user_id: str,
        is_admin: bool,
    ) -> DataSourceSampleRead:
        record = self.get(datasource_id=datasource_id, user_id=user_id, is_admin=is_admin)
        datasource = self._to_runtime_datasource(record)
        sampler = DataSampler(datasource=datasource, sample_limit=max(1, min(limit, 100)))
        sample = await sampler.sample_table(table_name)
        return DataSourceSampleRead(sql=sample.sql, rows=sample.rows, row_count=sample.row_count)

    def runtime_datasource(self, *, datasource_id: str, user_id: str, is_admin: bool):
        record = self.get(datasource_id=datasource_id, user_id=user_id, is_admin=is_admin)
        return self._to_runtime_datasource(record)

    def _validate_config(self, datasource_type: DataSourceType, config: dict) -> None:
        if datasource_type == DataSourceType.SQLITE:
            database_path = str(config.get("database_path") or "")
            if not database_path:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="SQLite database_path is required")
            if not Path(database_path).exists():
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="SQLite database_path does not exist")
            return
        if datasource_type == DataSourceType.DUCKDB:
            database_path = str(config.get("database_path") or config.get("path") or "")
            if not database_path:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="DuckDB database_path is required")
            return
        if datasource_type == DataSourceType.POSTGRESQL:
            required = {"host", "port", "database", "user"}
            missing = sorted(key for key in required if not config.get(key))
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"PostgreSQL config missing required fields: {', '.join(missing)}",
                )
            return

    def _to_runtime_datasource(self, record: DataSourceRecord):
        if record.type == DataSourceType.SQLITE:
            return SQLiteDataSource(database_path=str(record.config["database_path"]))
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"{record.type.value} runtime datasource is not implemented in this phase",
        )
