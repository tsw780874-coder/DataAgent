from __future__ import annotations

import pandas as pd

from app.data.connectors.base import DataConnector
from app.data.connectors.schemas import DataRetrievalRequest, DataRetrievalResult, DataSourceCandidate
from app.data_analysis.schema import ColumnSchema, DataSourceSchema, TableSchema
from app.external_providers import ConfigurableHttpJsonProvider, ExternalProviderConfigLoader


class ConfigurableExternalHttpJsonConnector(DataConnector):
    connector_type = "external_http_json"

    def __init__(self, candidate: DataSourceCandidate) -> None:
        self.candidate = candidate

    async def inspect_schema(self) -> DataSourceSchema:
        provider = self._provider_config()
        columns = [
            ColumnSchema(name=name, data_type="text", nullable=True)
            for name in provider.response.fields
        ]
        if "provider" not in provider.response.fields:
            columns.append(ColumnSchema(name="provider", data_type="text", nullable=False))
        return DataSourceSchema(tables=[TableSchema(name=provider.provider_id, columns=columns)])

    async def retrieve(self, request: DataRetrievalRequest) -> DataRetrievalResult:
        provider_config = self._provider_config()
        provider = ConfigurableHttpJsonProvider(
            provider_config,
            transport=self.candidate.config.get("_http_transport"),
        )
        result = await provider.fetch(
            query=request.query or "",
            limit=request.limit,
            parameters=request.parameters,
        )
        return DataRetrievalResult(
            source_id=self.candidate.source_id,
            connector_type=self.connector_type,
            query=request.query or "",
            frame=pd.DataFrame(result.rows),
        )

    def _provider_config(self):
        raw = self.candidate.config.get("provider")
        if not isinstance(raw, dict):
            raise ValueError("external_http_json connector requires provider config")
        return ExternalProviderConfigLoader.from_dict(raw)
