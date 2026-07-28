from dataclasses import dataclass

import pandas as pd

from app.data_analysis.datasource import DataSource


@dataclass(frozen=True)
class DataSample:
    sql: str
    rows: list[dict]
    row_count: int


class DataSampler:
    def __init__(self, *, datasource: DataSource, sample_limit: int = 20) -> None:
        self._datasource = datasource
        self._sample_limit = sample_limit

    async def sample_table(self, table_name: str) -> DataSample:
        safe_table = '"' + table_name.replace('"', '""') + '"'
        sql = f"SELECT * FROM {safe_table} LIMIT {self._sample_limit}"
        frame = await self._datasource.execute_query(sql)
        return self._to_sample(sql, frame)

    def _to_sample(self, sql: str, frame: pd.DataFrame) -> DataSample:
        return DataSample(sql=sql, rows=frame.to_dict(orient="records"), row_count=len(frame))
