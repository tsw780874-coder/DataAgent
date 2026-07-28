from dataclasses import dataclass

import pandas as pd

from app.data_analysis.datasource import DataSource
from app.data_analysis.schema import DataSourceSchema


@dataclass(frozen=True)
class SQLQueryResult:
    sql: str
    frame: pd.DataFrame


class SQLTool:
    def __init__(self, *, datasource: DataSource) -> None:
        self._datasource = datasource

    async def inspect_schema(self) -> DataSourceSchema:
        return await self._datasource.inspect_schema()

    async def query(self, sql: str) -> SQLQueryResult:
        frame = await self._datasource.execute_query(sql)
        return SQLQueryResult(sql=sql, frame=frame)
