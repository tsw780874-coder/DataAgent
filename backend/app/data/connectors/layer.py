from __future__ import annotations

from app.data.connectors.registry import DataConnectorRegistry
from app.data.connectors.schemas import DataRetrievalRequest, DataRetrievalResult, DataSourceCandidate


class DataConnectorLayer:
    def __init__(self, registry: DataConnectorRegistry) -> None:
        self.registry = registry

    async def retrieve(self, candidate: DataSourceCandidate, request: DataRetrievalRequest) -> DataRetrievalResult:
        connector = self.registry.create_connector(candidate)
        return await connector.retrieve(request)
