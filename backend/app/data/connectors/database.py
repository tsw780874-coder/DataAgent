from __future__ import annotations

from app.data.connectors.base import DataConnector
from app.data.connectors.schemas import DataRetrievalRequest, DataRetrievalResult, DataSourceCandidate
from app.data_analysis.datasource import SQLiteDataSource
from app.data_analysis.schema import DataSourceSchema
from app.data_layer.duckdb_engine import DuckDBOlapEngine


class DatabaseConnector(DataConnector):
    connector_type = "database"

    def __init__(self, candidate: DataSourceCandidate) -> None:
        self.candidate = candidate

    async def inspect_schema(self) -> DataSourceSchema:
        return await self._sqlite_datasource().inspect_schema()

    async def retrieve(self, request: DataRetrievalRequest) -> DataRetrievalResult:
        if request.sql:
            query = request.sql
        elif request.table_name:
            query = f'SELECT * FROM "{request.table_name.replace("\"", "\"\"")}" LIMIT {max(1, min(request.limit, 1000))}'
        else:
            raise ValueError("Database connector requires sql or table_name")

        if self.candidate.source_type == "sqlite":
            frame = await self._sqlite_datasource().execute_query(query)
            return DataRetrievalResult(
                source_id=self.candidate.source_id,
                connector_type=self.connector_type,
                query=query,
                frame=frame,
            )
        if self.candidate.source_type == "duckdb":
            database_path = str(self.candidate.config.get("database_path") or self.candidate.config.get("path") or ":memory:")
            frame = DuckDBOlapEngine(database_path=database_path).execute(query)
            return DataRetrievalResult(
                source_id=self.candidate.source_id,
                connector_type=self.connector_type,
                query=query,
                frame=frame,
            )
        if self.candidate.source_type == "postgresql":
            raise NotImplementedError("postgresql database connector requires production connection-pool implementation")
        raise NotImplementedError(f"{self.candidate.source_type} database connector is not implemented")

    def _sqlite_datasource(self) -> SQLiteDataSource:
        database_path = str(self.candidate.config.get("database_path") or self.candidate.config.get("path") or "")
        if not database_path:
            raise ValueError("SQLite database connector requires database_path")
        return SQLiteDataSource(database_path=database_path)
