from abc import ABC, abstractmethod
from contextlib import closing
from pathlib import Path
from typing import Any
import sqlite3

import pandas as pd

from app.data_analysis.schema import ColumnSchema, DataSourceSchema, TableSchema


class DataSource(ABC):
    @abstractmethod
    async def inspect_schema(self) -> DataSourceSchema:
        """Read schema from the real connected data source."""

    @abstractmethod
    async def execute_query(self, sql: str) -> pd.DataFrame:
        """Execute a read-only query against the real connected data source."""


class SQLiteDataSource(DataSource):
    def __init__(self, *, database_path: str) -> None:
        self.database_path = database_path

    async def inspect_schema(self) -> DataSourceSchema:
        self._ensure_database_exists()
        with closing(sqlite3.connect(self.database_path)) as conn:
            table_rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()
            tables: list[TableSchema] = []
            for (table_name,) in table_rows:
                column_rows = conn.execute(f"PRAGMA table_info({self._quote_identifier(table_name)})").fetchall()
                tables.append(
                    TableSchema(
                        name=table_name,
                        columns=[
                            ColumnSchema(
                                name=row[1],
                                data_type=row[2] or "UNKNOWN",
                                nullable=not bool(row[3]),
                            )
                            for row in column_rows
                        ],
                    )
                )
        return DataSourceSchema(tables=tables)

    async def execute_query(self, sql: str) -> pd.DataFrame:
        self._ensure_database_exists()
        self._validate_readonly_sql(sql)
        with closing(sqlite3.connect(self.database_path)) as conn:
            cursor = conn.execute(sql)
            columns = [description[0] for description in cursor.description or []]
            rows = cursor.fetchall()
        return pd.DataFrame(rows, columns=columns)

    def _ensure_database_exists(self) -> None:
        if not Path(self.database_path).exists():
            raise FileNotFoundError(f"SQLite database does not exist: {self.database_path}")

    def _validate_readonly_sql(self, sql: str) -> None:
        normalized = sql.strip().lower()
        if not normalized.startswith("select"):
            raise ValueError("Only read-only SELECT queries are allowed")
        forbidden = [" insert ", " update ", " delete ", " drop ", " alter ", " create ", " attach ", " detach "]
        padded = f" {normalized} "
        if ";" in normalized.rstrip(";"):
            raise ValueError("Multiple SQL statements are not allowed")
        if any(keyword in padded for keyword in forbidden):
            raise ValueError("Mutating SQL is not allowed")

    def _quote_identifier(self, identifier: str) -> str:
        return '"' + identifier.replace('"', '""') + '"'
