from __future__ import annotations

from typing import Any

import logging
from typing import Any

from app.data_intelligence.fallback import FallbackStrategy
from app.data_intelligence.fusion import DataFusionEngine
from app.data_intelligence.planner import DataAcquisitionPlanner
from app.data_intelligence.registry import DataSourceRegistry
from app.data_intelligence.retrieval_router import RetrievalRouter
from app.data_intelligence.schemas import DataIntelligenceResult, IntelligenceEvent

logger = logging.getLogger(__name__)


class DataIntelligenceService:
    def __init__(
        self,
        *,
        planner: DataAcquisitionPlanner | None = None,
        registry: DataSourceRegistry | None = None,
        retrieval_router: RetrievalRouter | None = None,
        fusion_engine: DataFusionEngine | None = None,
        fallback_strategy: FallbackStrategy | None = None,
        redis_cache: Any | None = None,
    ) -> None:
        self.planner = planner or DataAcquisitionPlanner()
        self.registry = registry or DataSourceRegistry()
        self.retrieval_router = retrieval_router or RetrievalRouter()
        self.fusion_engine = fusion_engine or DataFusionEngine()
        self.fallback_strategy = fallback_strategy or FallbackStrategy()
        self.redis_cache = redis_cache

    async def run(
        self,
        *,
        question: str,
        domain_intent: Any,
        datasource_records: list | None = None,
        online_search_config: dict | None = None,
        allow_rag: bool = False,
        rag_config: dict | None = None,
    ) -> DataIntelligenceResult:
        run_id = f"di_{domain_intent.domain}_{hash(question) & 0x7FFFFFFF:08x}"
        await self._cache_agent_state(run_id, {"phase": "planning", "question": question})

        events = [IntelligenceEvent(event="thinking", message="正在理解问题并规划真实数据获取")]
        plan = self.planner.plan(question=question, domain_intent=domain_intent)
        candidates = self.registry.list_candidates(
            plan=plan,
            datasource_records=datasource_records,
            online_search_config=online_search_config,
            rag_config=(rag_config or {}) if allow_rag else None,
        )
        retrieval = await self.retrieval_router.retrieve(plan=plan, candidates=candidates)
        events.extend(event for event in retrieval.events if event.event != "data_failed")
        if not retrieval.datasets:
            fallback = self.fallback_strategy.build_response(plan=plan, failures=retrieval.failures)
            events.extend(
                [
                    IntelligenceEvent(event="report", message=fallback.message),
                    IntelligenceEvent(event="completed", message="数据智能层已完成，但没有生成模拟结论"),
                ]
            )
            return DataIntelligenceResult("data_unavailable", plan, events, retrieval, None, fallback)

        await self._cache_agent_state(run_id, {"phase": "fusing", "sources": len(retrieval.datasets)})

        fused = self.fusion_engine.fuse(retrieval.datasets)
        events.extend(
            [
                IntelligenceEvent(event="analysis", message="正在基于已获取数据进行并行局部分析与融合"),
                IntelligenceEvent(event="chart", message="正在生成图表配置边界"),
                IntelligenceEvent(event="report", message="正在生成带来源约束的报告结构"),
                IntelligenceEvent(event="completed", message="多层数据智能检索与融合完成"),
            ]
        )
        result = DataIntelligenceResult("completed", plan, events, retrieval, fused, None)
        await self._cache_agent_state(run_id, {
            "phase": "completed",
            "status": result.status,
            "confidence": fused.confidence,
            "row_count": fused.row_count,
        })
        return result

    async def _cache_agent_state(self, run_id: str, state: dict[str, Any]) -> None:
        if self.redis_cache is None:
            return
        try:
            await self.redis_cache.set_agent_state(run_id, state, ttl_seconds=300)
        except Exception:
            logger.debug("Redis cache unavailable for agent state", exc_info=True)
