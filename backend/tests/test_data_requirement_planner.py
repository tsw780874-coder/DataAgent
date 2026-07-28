import os
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.data_requirements import DataRequirementPlanner
from app.domain import DomainKnowledgeRegistry, DomainRouter
from app.main import create_app


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-data-requirement-api"
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "requirementuser",
            "email": "requirementuser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "requirementuser", "password": "Secure123!"},
    )
    assert login_response.status_code == 200
    return client, login_response.json()["accessToken"]


def planner() -> DataRequirementPlanner:
    registry = DomainKnowledgeRegistry.from_default_configs()
    return DataRequirementPlanner(domain_router=DomainRouter(registry), domain_registry=registry)


def test_planner_identifies_realtime_gaming_question_requires_online_search() -> None:
    plan = planner().plan("当下比较火热的游戏")

    assert plan.domain_intent.domain == "gaming"
    assert plan.intent == "trend_analysis"
    assert plan.requires_citations is True
    assert [source.source_type for source in plan.required_sources] == ["web_search", "news_search"]
    assert plan.required_sources[0].freshness_days == 7
    assert {"trend", "ranking", "sentiment"} <= set(plan.analysis_skills)
    assert plan.missing_source_policy == "prompt_user_to_connect_datasource"


def test_planner_treats_hottest_game_question_as_online_search() -> None:
    plan = planner().plan("最火的游戏")

    assert plan.domain_intent.domain == "gaming"
    assert plan.intent == "trend_analysis"
    assert [source.source_type for source in plan.required_sources] == ["web_search", "news_search"]
    assert {"trend", "ranking", "sentiment"} <= set(plan.analysis_skills)
    assert plan.requires_citations is True


def test_planner_treats_generic_toutiao_hot_topic_as_online_search() -> None:
    plan = planner().plan("给我头条热点")

    assert plan.domain_intent.domain == "entertainment"
    assert plan.intent == "trend_analysis"
    assert [source.source_type for source in plan.required_sources] == ["web_search", "news_search"]
    assert {"trend", "ranking"} <= set(plan.analysis_skills)
    assert plan.requires_citations is True


def test_planner_identifies_enterprise_database_question_requires_database() -> None:
    plan = planner().plan("分析今年销售下降原因")

    assert plan.domain_intent.domain == "enterprise"
    assert plan.intent == "root_cause_analysis"
    assert plan.requires_citations is False
    assert [source.source_type for source in plan.required_sources] == ["database"]
    assert {"root_cause", "trend"} <= set(plan.analysis_skills)


def test_planner_identifies_healthcare_research_question_requires_knowledge_and_citations() -> None:
    plan = planner().plan("分析糖尿病最新研究趋势")

    assert plan.domain_intent.domain == "healthcare"
    assert plan.requires_citations is True
    assert {source.source_type for source in plan.required_sources} == {"web_search", "vector"}
    assert {"trend", "summarization"} <= set(plan.analysis_skills)


def test_data_requirement_api_requires_authentication(tmp_path: Path) -> None:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-data-requirement-api"
    client = TestClient(create_app())

    response = client.post("/api/v1/universal-analysis/data-requirements", json={"question": "当下比较火热的游戏"})

    assert response.status_code == 401


def test_data_requirement_api_returns_structured_plan(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.post(
        "/api/v1/universal-analysis/data-requirements",
        headers={"Authorization": f"Bearer {token}"},
        json={"question": "当下比较火热的游戏"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["domain_intent"]["domain"] == "gaming"
    assert payload["requires_citations"] is True
    assert payload["required_sources"][0]["source_type"] == "web_search"
    assert payload["required_sources"][0]["purpose"] == "current_popularity"
    assert "ranking" in payload["analysis_skills"]


def test_capabilities_include_data_requirement_planning_and_news_search(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.get(
        "/api/v1/universal-analysis/capabilities",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert "data_requirement_planning" in payload["planning_capabilities"]
    assert "web_search" in payload["data_connectors"]
    assert "news_search" in payload["data_connectors"]
