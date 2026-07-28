from __future__ import annotations

import asyncio
from typing import Any

import pandas as pd

from app.data.connectors import DataConnectorRegistry, DataRetrievalRequest, DataSourceCandidate
from app.data.connectors.schemas import DataRetrievalResult
from app.data_intelligence.schemas import (
    DataAcquisitionPlan,
    IntelligenceEvent,
    IntelligenceSourceCandidate,
    RetrievalFailure,
    RetrievalRouterResult,
    RetrievedDataset,
)
from app.data_intelligence.validation import DataValidator


class RetrievalRouter:
    def __init__(
        self,
        *,
        connector_factory: dict[str, Any] | None = None,
        connector_registry: DataConnectorRegistry | None = None,
        rag_search_service: Any | None = None,
    ) -> None:
        self.connector_factory = connector_factory or {}
        self.connector_registry = connector_registry or DataConnectorRegistry.with_default_connectors()
        self.rag_search_service = rag_search_service
        self.validator = DataValidator()

    async def retrieve(self, *, plan: DataAcquisitionPlan, candidates: list[IntelligenceSourceCandidate]) -> RetrievalRouterResult:
        events = [
            IntelligenceEvent(
                event="searching",
                message=f"正在并行检索 {candidate.name}",
                level=candidate.level,
                source_id=candidate.source_id,
                payload={"source_type": candidate.source_type, "connector_type": candidate.connector_type},
            )
            for candidate in candidates
        ]
        tasks = [asyncio.create_task(self._retrieve_one(plan, candidate)) for candidate in candidates]
        datasets: list[RetrievedDataset] = []
        failures: list[RetrievalFailure] = []
        if tasks:
            results = await asyncio.gather(*tasks)
            for item in results:
                if isinstance(item, RetrievedDataset):
                    datasets.append(item)
                    events.append(
                        IntelligenceEvent(
                            event="data_found",
                            message=f"已获取 {item.row_count} 行真实数据",
                            level=item.level,
                            source_id=item.source_id,
                            payload={"row_count": item.row_count, "provider": item.provider},
                        )
                    )
                else:
                    failures.append(item)
                    events.append(
                        IntelligenceEvent(
                            event="data_failed",
                            message=item.error,
                            level=item.level,
                            source_id=item.source_id,
                            payload={"source_type": item.source_type},
                        )
                    )
        status = "success" if datasets and not failures else "partial_success" if datasets else "failed"
        return RetrievalRouterResult(status=status, datasets=datasets, failures=failures, events=events)

    async def _retrieve_one(self, plan: DataAcquisitionPlan, candidate: IntelligenceSourceCandidate) -> RetrievedDataset | RetrievalFailure:
        try:
            if candidate.connector_type == "rag_vector":
                if self.rag_search_service is None:
                    raise RuntimeError("RAG search service is not configured")
                result = await self._retrieve_rag(plan, candidate)
                dataset = RetrievedDataset.from_retrieval_result(
                    level=candidate.level,
                    source_type=candidate.source_type,
                    provider=candidate.provider or "milvus",
                    result=result,
                )
                if not self.validator.is_valid(dataset, requires_citations=plan.requires_citations):
                    return RetrievalFailure(candidate.source_id, candidate.level, candidate.source_type, "数据为空或缺少必要引用")
                return dataset
            connector = self._connector_for(candidate)
            result = await connector.retrieve(
                DataRetrievalRequest(
                    query=plan.question,
                    limit=int(candidate.config.get("limit") or candidate.config.get("max_results") or 10),
                    parameters={"freshness_days": self._freshness_days(plan, candidate)},
                )
            )
            dataset = RetrievedDataset.from_retrieval_result(
                level=candidate.level,
                source_type=candidate.source_type,
                provider=candidate.provider or str(candidate.config.get("provider") or candidate.connector_type),
                result=result,
            )
            if not self.validator.is_valid(dataset, requires_citations=plan.requires_citations):
                return RetrievalFailure(candidate.source_id, candidate.level, candidate.source_type, "数据为空或缺少必要引用")
            return dataset
        except Exception as exc:
            return RetrievalFailure(candidate.source_id, candidate.level, candidate.source_type, str(exc))

    def _connector_for(self, candidate: IntelligenceSourceCandidate):
        if candidate.source_id in self.connector_factory:
            return self.connector_factory[candidate.source_id]
        return self.connector_registry.create_connector(
            DataSourceCandidate(
                source_id=candidate.source_id,
                name=candidate.name,
                source_type=candidate.source_type,
                connector_type=candidate.connector_type,
                config=candidate.config,
            )
        )

    def _freshness_days(self, plan: DataAcquisitionPlan, candidate: IntelligenceSourceCandidate) -> int:
        for source in plan.required_sources:
            if source.level == candidate.level:
                return int(source.freshness_days or 7)
        return 7

    async def _retrieve_rag(self, plan: DataAcquisitionPlan, candidate: IntelligenceSourceCandidate) -> DataRetrievalResult:
        search_result = await self.rag_search_service.search(
            query=plan.question,
            domain=plan.domain,
            top_k=int(candidate.config.get("top_k") or 5),
        )
        frame = pd.DataFrame(
            [
                {
                    "title": chunk.title,
                    "url": chunk.source_url,
                    "source": chunk.source_name or "RAG",
                    "snippet": chunk.content,
                    "content": chunk.content,
                    "score": chunk.score,
                    "domain": chunk.domain,
                    "document_id": chunk.document_id,
                    "chunk_id": chunk.chunk_id,
                    "metadata": chunk.metadata,
                }
                for chunk in search_result.chunks
            ]
        )
        return DataRetrievalResult(
            source_id=candidate.source_id,
            connector_type=candidate.connector_type,
            query=plan.question,
            frame=frame,
        )
