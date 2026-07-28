from pathlib import Path
from typing import Any

import pandas as pd


class DuckDBOlapEngine:
    """DuckDB-backed OLAP execution engine.

    The dependency is loaded lazily so the application can boot in environments
    where DuckDB has not been installed yet.

    Connection lifecycle: each call to ``execute`` / ``attach_*`` opens and
    closes its own connection.  For multi-step workflows (attach a view, then
    query it) the caller must use a **file-backed** ``database_path`` so that
    the DuckDB catalog persists across connections.  The default ``:memory:``
    path is only suitable for single-shot queries.
    """

    def __init__(self, *, database_path: str = ":memory:") -> None:
        self.database_path = database_path

    # ---- public API --------------------------------------------------------

    def execute(self, sql: str, parameters: list[Any] | None = None) -> pd.DataFrame:
        self._validate_readonly_sql(sql)
        duckdb = self._import_duckdb()
        connection = duckdb.connect(self.database_path)
        try:
            return connection.execute(sql, parameters or []).df()
        finally:
            connection.close()

    def attach_parquet(self, *, view_name: str, parquet_path: str) -> None:
        """Register a Parquet file as a DuckDB view."""
        if not Path(parquet_path).exists():
            raise FileNotFoundError(parquet_path)
        duckdb = self._import_duckdb()
        connection = duckdb.connect(self.database_path)
        try:
            connection.execute(
                f'CREATE OR REPLACE VIEW "{view_name}" AS SELECT * FROM read_parquet(\'{parquet_path}\')',
            )
        finally:
            connection.close()

    def attach_csv(self, *, view_name: str, csv_path: str) -> None:
        """Register a CSV file as a DuckDB view."""
        if not Path(csv_path).exists():
            raise FileNotFoundError(csv_path)
        duckdb = self._import_duckdb()
        connection = duckdb.connect(self.database_path)
        try:
            connection.execute(
                f"CREATE OR REPLACE VIEW \"{view_name}\" AS SELECT * FROM read_csv_auto('{csv_path}')",
            )
        finally:
            connection.close()

    # ---- internal ----------------------------------------------------------

    @staticmethod
    def _import_duckdb():
        try:
            import duckdb

            return duckdb
        except ImportError as exc:
            raise RuntimeError("duckdb is required for OLAP analysis execution") from exc

    def _validate_readonly_sql(self, sql: str) -> None:
        normalized = sql.strip().lower()
        if not normalized.startswith("select"):
            raise ValueError("DuckDB OLAP engine only allows SELECT queries")
