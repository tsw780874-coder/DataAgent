from __future__ import annotations

import asyncio
from dataclasses import dataclass

import pandas as pd

from app.data.connectors import DataRetrievalResult
from app.data_intelligence import (
    DataAcquisitionPlanner,
    DataFusionEngine,
    DataIntelligenceService,
    DataSourceRegistry,
    FallbackStrategy,
    RetrievalLevel,
    RetrievalRouter,
    RetrievedDataset,
)


@dataclass(frozen=True)
class FakeDomainIntent:
    domain: str = "gaming"
    intent: str = "trend_analysis"
    analysis_types: list[str] | None = None
    sub_domain: str | None = None


class FakeConnector:
    def __init__(self, result: DataRetrievalResult | Exception, delay: float = 0.0) -> None:
        self.result = result
        self.delay = delay

    async def retrieve(self, _request):
        await asyncio.sleep(self.delay)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def test_data_acquisition_planner_prefers_parallel_realtime_sources() -> None:
    plan = DataAcquisitionPlanner().plan(
        question="当前最火的游戏",
        domain_intent=FakeDomainIntent(analysis_types=["trend", "ranking"]),
    )

    assert plan.domain == "gaming"
    assert plan.intent == "trend_analysis"
    assert plan.parallel is True
    assert plan.requires_citations is True
    assert [source.level for source in plan.required_sources] == [
        RetrievalLevel.ENTERPRISE,
        RetrievalLevel.DOMAIN,
        RetrievalLevel.WEB_SEARCH,
        RetrievalLevel.RAG,
    ]
    assert "ranking" in plan.analysis_skills


def test_retrieval_router_runs_candidates_in_parallel_and_keeps_successful_data() -> None:
    fast_web = RetrievedDataset.from_retrieval_result(
        level=RetrievalLevel.WEB_SEARCH,
        source_type="web_search",
        provider="auto",
        result=DataRetrievalResult(
            source_id="web",
            connector_type="web_search",
            query="当前最火的游戏",
            frame=pd.DataFrame([{"title": "热门游戏榜", "url": "https://example.cn", "source": "example"}]),
        ),
    )
    slow_database = RetrievedDataset.from_retrieval_result(
        level=RetrievalLevel.ENTERPRISE,
        source_type="database",
        provider="enterprise",
        result=DataRetrievalResult(
            source_id="db",
            connector_type="database",
            query="select * from games",
            frame=pd.DataFrame([{"game": "A", "revenue": 100}]),
        ),
    )
    router = RetrievalRouter(
        connector_factory={
            "web": FakeConnector(fast_web.raw_result, delay=0.01),
            "db": FakeConnector(slow_database.raw_result, delay=0.05),
            "rag": FakeConnector(ValueError("RAG not configured"), delay=0.02),
        }
    )
    plan = DataAcquisitionPlanner().plan(
        question="当前最火的游戏",
        domain_intent=FakeDomainIntent(analysis_types=["trend"]),
    )
    candidates = [
        DataSourceRegistry.candidate("db", "企业数据库", RetrievalLevel.ENTERPRISE, "database", "database"),
        DataSourceRegistry.candidate("web", "在线搜索", RetrievalLevel.WEB_SEARCH, "web_search", "web_search"),
        DataSourceRegistry.candidate("rag", "本地知识库", RetrievalLevel.RAG, "vector", "vector"),
    ]

    result = asyncio.run(router.retrieve(plan=plan, candidates=candidates))

    assert [event.event for event in result.events][:3] == ["searching", "searching", "searching"]
    assert result.status == "partial_success"
    assert {dataset.source_id for dataset in result.datasets} == {"web", "db"}
    assert result.failures[0].source_id == "rag"


def test_data_fusion_preserves_citations_and_confidence() -> None:
    dataset = RetrievedDataset.from_retrieval_result(
        level=RetrievalLevel.WEB_SEARCH,
        source_type="web_search",
        provider="auto",
        result=DataRetrievalResult(
            source_id="web",
            connector_type="web_search",
            query="当前最火的游戏",
            frame=pd.DataFrame(
                [
                    {
                        "title": "热门游戏榜",
                        "url": "https://example.cn/hot-games",
                        "source": "example",
                        "snippet": "热度上升",
                    }
                ]
            ),
        ),
    )

    fused = DataFusionEngine().fuse([dataset])

    assert fused.row_count == 1
    assert fused.confidence >= 0.7
    assert fused.citations[0]["url"] == "https://example.cn/hot-games"
    assert fused.sources[0]["level"] == "web_search"


def test_fallback_strategy_never_generates_fake_conclusions() -> None:
    plan = DataAcquisitionPlanner().plan(
        question="当前最火的游戏",
        domain_intent=FakeDomainIntent(analysis_types=["trend"]),
    )

    fallback = FallbackStrategy().build_response(plan=plan, failures=[])

    assert fallback.status == "data_unavailable"
    assert fallback.fake_data_used is False
    assert "不会生成离线模拟结论" in fallback.message


def test_data_intelligence_service_streams_parallel_events_before_final_report() -> None:
    plan = DataAcquisitionPlanner().plan(
        question="当前最火的游戏",
        domain_intent=FakeDomainIntent(analysis_types=["trend", "ranking"]),
    )
    router = RetrievalRouter(
        connector_factory={
            "web": FakeConnector(
                DataRetrievalResult(
                    source_id="web",
                    connector_type="web_search",
                    query="当前最火的游戏",
                    frame=pd.DataFrame([{"title": "热门游戏榜", "url": "https://example.cn", "source": "example"}]),
                ),
                delay=0.01,
            )
        }
    )
    service = DataIntelligenceService(
        planner=DataAcquisitionPlanner(),
        registry=DataSourceRegistry(static_candidates=[
            DataSourceRegistry.candidate("web", "在线搜索", RetrievalLevel.WEB_SEARCH, "web_search", "web_search")
        ]),
        retrieval_router=router,
        fusion_engine=DataFusionEngine(),
        fallback_strategy=FallbackStrategy(),
    )

    result = asyncio.run(service.run(question="当前最火的游戏", domain_intent=FakeDomainIntent(analysis_types=["trend", "ranking"])))

    assert result.status == "completed"
    assert result.fused_data is not None
    assert [event.event for event in result.events] == [
        "thinking",
        "searching",
        "data_found",
        "analysis",
        "chart",
        "report",
        "completed",
    ]
    assert result.plan.domain == plan.domain
