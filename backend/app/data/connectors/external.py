from __future__ import annotations

from app.data.connectors.base import DataConnector
from app.data.connectors.schemas import DataRetrievalRequest, DataRetrievalResult, DataSourceCandidate
from app.data_analysis.schema import DataSourceSchema


class ExternalConnectorPlaceholder(DataConnector):
    def __init__(self, *, connector_type: str, candidate: DataSourceCandidate) -> None:
        self.connector_type = connector_type
        self.candidate = candidate

    async def inspect_schema(self) -> DataSourceSchema:
        raise NotImplementedError(f"{self.connector_type} connector requires a concrete implementation")

    async def retrieve(self, request: DataRetrievalRequest) -> DataRetrievalResult:
        raise NotImplementedError(f"{self.connector_type} connector requires a concrete implementation")
