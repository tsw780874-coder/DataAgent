from __future__ import annotations

from app.data.connectors.base import DataConnector
import pandas as pd

from app.data.connectors.online_schemas import OnlineSearchRequest
from app.data.connectors.search_providers import SearchProviderError, SearchProviderRouter, build_search_provider
from app.data.connectors.schemas import DataRetrievalRequest, DataRetrievalResult, DataSourceCandidate
from app.data_analysis.schema import ColumnSchema, DataSourceSchema, TableSchema


class OnlineSearchConnectorBase(DataConnector):
    table_name = "online_search_results"
    provider_kind = "online_search"

    def __init__(self, candidate: DataSourceCandidate) -> None:
        self.candidate = candidate

    async def inspect_schema(self) -> DataSourceSchema:
        return DataSourceSchema(
            tables=[
                TableSchema(
                    name=self.table_name,
                    columns=[
                        ColumnSchema(name="title", data_type="text", nullable=False),
                        ColumnSchema(name="url", data_type="text", nullable=False),
                        ColumnSchema(name="source", data_type="text", nullable=False),
                        ColumnSchema(name="snippet", data_type="text", nullable=True),
                        ColumnSchema(name="published_at", data_type="text", nullable=True),
                        ColumnSchema(name="credibility_score", data_type="float", nullable=False),
                    ],
                )
            ]
        )

    async def retrieve(self, request: DataRetrievalRequest) -> DataRetrievalResult:
        search_request = self._to_online_request(request)
        if not self._has_configured_provider():
            raise NotImplementedError(
                f"{self.connector_type} connector requires a configured provider before searching: {search_request.query}"
            )
        try:
            if str(self.candidate.config.get("provider") or "").lower() == "auto":
                response = await self._retrieve_with_auto_fallback(search_request)
            else:
                response = await build_search_provider(self.candidate.config).search(search_request)
        except SearchProviderError as exc:
            raise ValueError(str(exc)) from exc
        return DataRetrievalResult(
            source_id=self.candidate.source_id,
            connector_type=self.connector_type,
            query=search_request.query,
            frame=pd.DataFrame(response.to_rows()),
        )

    async def _retrieve_with_auto_fallback(self, search_request: OnlineSearchRequest):
        providers = SearchProviderRouter(self.candidate.config).select_providers(search_request)
        errors: list[str] = []
        for provider in providers:
            try:
                response = await provider.search(search_request)
            except SearchProviderError as exc:
                errors.append(str(exc))
                continue
            if response.results:
                if search_request.require_citations and not any(
                    str(result.url or "").strip() for result in response.results
                ):
                    errors.append(f"{response.provider} returned results without citations")
                    continue
                return response
            errors.append(f"{response.provider} returned 0 results")
        if errors:
            raise SearchProviderError("; ".join(errors))
        raise SearchProviderError("No configured online search provider is available")

    def _to_online_request(self, request: DataRetrievalRequest) -> OnlineSearchRequest:
        configured_limit = int(self.candidate.config.get("max_results") or self.candidate.config.get("limit") or request.limit)
        configured_freshness = int(self.candidate.config.get("freshness_days") or request.parameters.get("freshness_days") or 7)
        return OnlineSearchRequest(
            query=request.query or request.sql or "",
            limit=configured_limit,
            freshness_days=configured_freshness,
            require_citations=bool(self.candidate.config.get("require_citations", True)),
        )

    def _has_configured_provider(self) -> bool:
        if self.candidate.config.get("api_key"):
            return True
        provider = str(self.candidate.config.get("provider") or "tavily").lower()
        key_names = {
            f"{provider}_api_key",
            "tavily_api_key",
            "brave_api_key",
            "baidu_qianfan_api_key",
            "tianapi_hot_rank_api_key",
            "alapi_hot_rank_api_key",
        }
        return any(self.candidate.config.get(key) for key in key_names)
