from __future__ import annotations

from pathlib import Path

import pandas as pd

from app.data.connectors.base import DataConnector
from app.data.connectors.schemas import DataRetrievalRequest, DataRetrievalResult, DataSourceCandidate
from app.data_analysis.schema import ColumnSchema, DataSourceSchema, TableSchema


class FileConnector(DataConnector):
    connector_type = "file"

    def __init__(self, candidate: DataSourceCandidate) -> None:
        self.candidate = candidate

    async def inspect_schema(self) -> DataSourceSchema:
        frame = self._read_frame(limit=50)
        return DataSourceSchema(
            tables=[
                TableSchema(
                    name=Path(self._file_path()).stem,
                    columns=[
                        ColumnSchema(name=str(column), data_type=str(dtype), nullable=True)
                        for column, dtype in frame.dtypes.items()
                    ],
                )
            ]
        )

    async def retrieve(self, request: DataRetrievalRequest) -> DataRetrievalResult:
        frame = self._read_frame(limit=request.limit)
        return DataRetrievalResult(
            source_id=self.candidate.source_id,
            connector_type=self.connector_type,
            query=self._file_path(),
            frame=frame,
        )

    def _read_frame(self, *, limit: int) -> pd.DataFrame:
        path = Path(self._file_path())
        if not path.exists():
            raise FileNotFoundError(path)
        if path.suffix.lower() == ".csv":
            return pd.read_csv(path).head(max(1, limit))
        raise NotImplementedError(f"File connector only supports CSV in this phase: {path.suffix}")

    def _file_path(self) -> str:
        file_path = str(self.candidate.config.get("file_path") or self.candidate.config.get("path") or "")
        if not file_path:
            raise ValueError("File connector requires file_path")
        return file_path
