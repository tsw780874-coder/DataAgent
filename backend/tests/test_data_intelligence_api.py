import os
import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.data_intelligence import DataAcquisitionPlanner, DataIntelligenceService, DataSourceRegistry, RetrievalRouter
from app.data_intelligence.schemas import RetrievalLevel
from app.domain import DomainIntent
from app.main import create_app
from app.rag.schemas import RagSearchChunk, RagSearchResult


def create_client_and_token(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-data-intelligence-api"
    os.environ["DATAAGENT_ONLINE_SEARCH_PROVIDER"] = "auto"
    os.environ["DATAAGENT_TIANAPI_HOT_RANK_API_KEY"] = ""
    os.environ["DATAAGENT_ALAPI_HOT_RANK_API_KEY"] = ""
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "inteluser",
            "email": "inteluser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "inteluser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def test_data_intelligence_run_requires_authentication(tmp_path: Path) -> None:
    client, _ = create_client_and_token(tmp_path)

    response = client.post("/api/v1/data-intelligence/run", json={"question": "当前最火的游戏"})

    assert response.status_code == 401


def test_data_intelligence_run_returns_parallel_events_and_fused_sources(tmp_path: Path) -> None:
    from unittest import mock
    import pandas as pd
    from app.data.connectors.schemas import DataRetrievalResult

    client, token = create_client_and_token(tmp_path)

    mock_result = DataRetrievalResult(
        source_id="web_search_auto",
        connector_type="web_search",
        query="当前最火的游戏",
        frame=pd.DataFrame([
            {
                "title": "当前热门游戏榜",
                "url": "https://example.cn/hot-games",
                "source": "example",
                "snippet": "多款游戏讨论热度上升。",
            }
        ]),
    )
    with mock.patch(
        "app.data.connectors.web_search.WebSearchConnector.retrieve",
        return_value=mock_result,
    ):
        response = client.post(
            "/api/v1/data-intelligence/run",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "question": "当前最火的游戏",
                "allow_online_search": True,
                "online_search_config": {
                    "provider": "auto",
                    "tianapi_hot_rank_api_key": "fake-tianapi-key",
                },
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "completed"
    assert payload["plan"]["domain"] == "gaming"
    assert payload["fused_data"]["row_count"] == 1
    assert payload["fused_data"]["citations"][0]["url"] == "https://example.cn/hot-games"
    assert [event["event"] for event in payload["events"]] == [
        "thinking",
        "searching",
        "data_found",
        "analysis",
        "chart",
        "report",
        "completed",
    ]


class FakeRagSearchService:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def search(self, *, query: str, domain: str | None = None, top_k: int = 5) -> RagSearchResult:
        self.calls.append({"query": query, "domain": domain, "top_k": top_k})
        return RagSearchResult(
            query=query,
            domain=domain,
            top_k=top_k,
            chunks=[
                RagSearchChunk(
                    chunk_id="rag_finance_1",
                    document_id="finance_doc",
                    title="Finance RAG",
                    content="新能源股票趋势需要结合行业景气度与风险披露。",
                    domain=domain or "finance",
                    source_name="CFA Knowledge",
                    source_url="https://example.org/rag-finance",
                    score=0.88,
                    metadata={"section_title": "Trend"},
                )
            ],
        )


def test_data_intelligence_service_retrieves_rag_chunks_with_domain_filter() -> None:
    rag_service = FakeRagSearchService()
    service = DataIntelligenceService(
        planner=DataAcquisitionPlanner(),
        registry=DataSourceRegistry(),
        retrieval_router=RetrievalRouter(rag_search_service=rag_service),
    )

    result = asyncio.run(service.run(
        question="分析新能源股票趋势",
        domain_intent=DomainIntent(
            domain="finance",
            sub_domain="stock",
            intent="trend_analysis",
            analysis_types=["trend"],
            confidence=0.9,
            routing_strategy="test",
        ),
        allow_rag=True,
    ))

    assert result.status == "completed"
    assert rag_service.calls == [{"query": "分析新能源股票趋势", "domain": "finance", "top_k": 5}]
    assert result.retrieval.datasets[0].level == RetrievalLevel.RAG
    assert result.fused_data is not None
    assert result.fused_data.citations[0]["url"] == "https://example.org/rag-finance"


def test_data_intelligence_stream_emits_sse_events(tmp_path: Path) -> None:
    client, token = create_client_and_token(tmp_path)

    with client.stream(
        "POST",
        "/api/v1/data-intelligence/run/stream",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question": "当前最火的游戏",
            "allow_online_search": False,
        },
    ) as response:
        body = response.read().decode("utf-8")

    assert response.status_code == 200
    assert "event: thinking" in body
    assert "event: completed" in body
    assert "data_unavailable" in body
