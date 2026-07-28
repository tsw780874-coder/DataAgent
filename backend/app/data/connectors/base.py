from __future__ import annotations

from abc import ABC, abstractmethod

from app.data_analysis.schema import DataSourceSchema
from app.data.connectors.schemas import DataRetrievalRequest, DataRetrievalResult


class DataConnector(ABC):
    connector_type: str

    @abstractmethod
    async def inspect_schema(self) -> DataSourceSchema:
        raise NotImplementedError

    @abstractmethod
    async def retrieve(self, request: DataRetrievalRequest) -> DataRetrievalResult:
        raise NotImplementedError
