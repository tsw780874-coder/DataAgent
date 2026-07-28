from __future__ import annotations

from app.data.connectors import DataSourceCandidate
from app.data_intelligence.schemas import IntelligenceSourceCandidate, RetrievalLevel
from app.external_providers import ExternalProviderRegistry


class DataSourceRegistry:
    def __init__(
        self,
        static_candidates: list[IntelligenceSourceCandidate] | None = None,
        external_provider_registry: ExternalProviderRegistry | None = None,
    ) -> None:
        self._static_candidates = static_candidates or []
        self._external_provider_registry = external_provider_registry

    @staticmethod
    def candidate(
        source_id: str,
        name: str,
        level: RetrievalLevel,
        source_type: str,
        connector_type: str,
        *,
        provider: str = "",
        config: dict | None = None,
    ) -> IntelligenceSourceCandidate:
        return IntelligenceSourceCandidate(
            source_id=source_id,
            name=name,
            level=level,
            source_type=source_type,
            connector_type=connector_type,
            provider=provider,
            config=config or {},
        )

    def list_candidates(
        self,
        *,
        plan,
        datasource_records: list | None = None,
        online_search_config: dict | None = None,
        rag_config: dict | None = None,
    ) -> list[IntelligenceSourceCandidate]:
        candidates = list(self._static_candidates)
        for record in datasource_records or []:
            data_candidate = DataSourceCandidate.from_datasource_record(record)
            candidates.append(
                IntelligenceSourceCandidate(
                    source_id=data_candidate.source_id,
                    name=data_candidate.name,
                    level=RetrievalLevel.ENTERPRISE,
                    source_type=data_candidate.source_type,
                    connector_type=data_candidate.connector_type,
                    provider="enterprise",
                    config=data_candidate.config,
                )
            )
        if online_search_config and any(str(key).endswith("_api_key") and value for key, value in online_search_config.items()):
            candidates.append(
                IntelligenceSourceCandidate(
                    source_id="online_search_auto",
                    name="在线搜索",
                    level=RetrievalLevel.WEB_SEARCH,
                    source_type="web_search",
                    connector_type="web_search",
                    provider=str(online_search_config.get("provider") or "auto"),
                    config=online_search_config,
                )
            )
        if rag_config is not None:
            candidates.append(
                IntelligenceSourceCandidate(
                    source_id="rag_knowledge_auto",
                    name="RAG Knowledge Retrieval",
                    level=RetrievalLevel.RAG,
                    source_type="vector",
                    connector_type="rag_vector",
                    provider=str(rag_config.get("provider") or "milvus"),
                    config=rag_config,
                )
            )
        if self._external_provider_registry:
            for provider in self._external_provider_registry.list(domain=plan.domain):
                provider_payload = provider.safe_dict()
                candidates.append(
                    IntelligenceSourceCandidate(
                        source_id=f"external:{provider.provider_id}",
                        name=provider.display_name,
                        level=RetrievalLevel.DOMAIN,
                        source_type=provider.source_type,
                        connector_type="external_http_json",
                        provider=provider.provider_id,
                        config={"provider": provider_payload},
                    )
                )
        required_levels = {source.level for source in plan.required_sources}
        required_source_types = {source.source_type for source in plan.required_sources}
        return [
            candidate
            for candidate in candidates
            if candidate.level in required_levels and (
                candidate.level == RetrievalLevel.DOMAIN  # DOMAIN level accepts all source_types from external providers
                or candidate.source_type in required_source_types
            )
        ]
