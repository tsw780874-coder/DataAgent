import os
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app


def create_client_with_user(tmp_path: Path) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    for key in [
        "DATAAGENT_BAIDU_QIANFAN_SEARCH_API_KEY",
        "DATAAGENT_TIANAPI_HOT_RANK_API_KEY",
        "DATAAGENT_ALAPI_HOT_RANK_API_KEY",
        "DATAAGENT_BRAVE_SEARCH_API_KEY",
        "DATAAGENT_TAVILY_API_KEY",
        "DATAAGENT_ONLINE_SEARCH_ENABLED",
    ]:
        os.environ.pop(key, None)
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-universal-analysis-api"
    os.environ["DATAAGENT_EMBEDDING_PROVIDER"] = "deterministic"
    client = TestClient(create_app())
    client.post(
        "/api/v1/auth/register",
        json={
            "username": "universaluser",
            "email": "universaluser@example.com",
            "password": "Secure123!",
            "confirm_password": "Secure123!",
        },
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"usernameOrEmail": "universaluser", "password": "Secure123!"},
    )
    return client, login_response.json()["accessToken"]


def create_sqlite_database(path: Path) -> None:
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL)")
        conn.executemany(
            "INSERT INTO sales_daily(date, revenue) VALUES (?, ?)",
            [("2026-01-01", 100.0), ("2026-01-02", 120.0), ("2026-01-03", 150.0)],
        )
        conn.commit()


def test_universal_analysis_templates_api_requires_authentication(tmp_path: Path) -> None:
    get_settings.cache_clear()
    os.environ["DATAAGENT_AUTH_DATABASE_PATH"] = str(tmp_path / "auth.sqlite3")
    os.environ["DATAAGENT_APP_STATE_DATABASE_PATH"] = str(tmp_path / "state.sqlite3")
    os.environ["DATAAGENT_JWT_SECRET"] = "test-secret-for-universal-analysis-api"
    os.environ["DATAAGENT_EMBEDDING_PROVIDER"] = "deterministic"
    client = TestClient(create_app())

    response = client.get("/api/v1/universal-analysis/templates")

    assert response.status_code == 401


def test_universal_analysis_templates_api_lists_configured_templates(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.get("/api/v1/universal-analysis/templates", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    templates = response.json()
    names = {template["template_name"] for template in templates}
    assert {"trend_analysis", "root_cause_analysis", "sentiment_analysis"} <= names
    trend = next(template for template in templates if template["template_name"] == "trend_analysis")
    assert trend["required_analysis_skills"] == ["trend"]
    assert trend["pipeline"][0]["step_id"] == "domain.route"


def test_universal_analysis_capabilities_api_lists_skills_and_connectors(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.get("/api/v1/universal-analysis/capabilities", headers={"Authorization": f"Bearer {token}"})

    assert response.status_code == 200
    payload = response.json()
    assert "trend" in payload["analysis_skills"]
    assert "root_cause" in payload["analysis_skills"]
    assert "database" in payload["data_connectors"]
    assert "file" in payload["data_connectors"]


def test_universal_analysis_sql_plan_api_generates_reviewable_plan_without_execution(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)
    db_path = tmp_path / "enterprise.db"
    create_sqlite_database(db_path)
    datasource_response = client.post(
        "/api/v1/datasources",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Enterprise SQLite",
            "type": "sqlite",
            "config": {"database_path": str(db_path)},
        },
    )
    datasource_id = datasource_response.json()["id"]

    response = client.post(
        "/api/v1/universal-analysis/sql-plan",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question": "分析企业销售收入趋势",
            "datasource_id": datasource_id,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["requires_review"] is True
    assert payload["read_only"] is True
    assert payload["audit_id"].startswith("sql_audit_")
    assert payload["audit"]["allowed"] is True
    assert payload["domain_intent"]["domain"] == "enterprise"
    assert payload["sql_plan"]["table_name"] == "sales_daily"
    assert payload["sql_plan"]["metric_column"] == "revenue"
    assert payload["sql_plan"]["sql"].endswith("LIMIT 1000")
    assert payload["execution_request"]["sql"].lower().startswith("select")
    assert payload["execution_request"]["metric_column"] == "metric"
    assert payload["execution_request"]["time_column"] == "date"


def test_universal_analysis_run_api_executes_real_datasource_chain(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)
    db_path = tmp_path / "enterprise.db"
    create_sqlite_database(db_path)
    datasource_response = client.post(
        "/api/v1/datasources",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Enterprise SQLite",
            "type": "sqlite",
            "config": {"database_path": str(db_path)},
        },
    )
    datasource_id = datasource_response.json()["id"]

    response = client.post(
        "/api/v1/universal-analysis/run",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question": "分析企业销售收入趋势",
            "datasource_id": datasource_id,
            "sql": "SELECT date, revenue AS metric FROM sales_daily ORDER BY date",
            "metric_column": "metric",
            "time_column": "date",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["domain_intent"]["domain"] == "enterprise"
    assert payload["workflow_template"]["template_name"] == "trend_analysis"
    assert payload["selected_data_source"]["source_id"] == datasource_id
    assert payload["data"]["row_count"] == 3
    assert payload["analysis_results"][0]["skill_name"] == "trend"
    assert payload["analysis_results"][0]["summary"]["direction"] == "up"
    assert payload["chart"]["kind"] == "line"
    assert payload["report"]["title"]
    assert [step["name"] for step in payload["trace"]["steps"]] == [
        "domain.route",
        "workflow_template.select",
        "data_source.select",
        "data.retrieve",
        "analysis_skill.select",
        "analysis.execute",
        "visualization.generate",
        "report.generate",
    ]


def test_universal_analysis_run_api_rejects_missing_datasource(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)

    response = client.post(
        "/api/v1/universal-analysis/run",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question": "分析企业销售收入趋势",
            "datasource_id": "missing",
            "sql": "SELECT 1 AS metric",
            "metric_column": "metric",
        },
    )

    assert response.status_code == 404


def test_universal_analysis_run_api_rejects_sensitive_field_query(tmp_path: Path) -> None:
    client, token = create_client_with_user(tmp_path)
    db_path = tmp_path / "enterprise.db"
    with closing(sqlite3.connect(db_path)) as conn:
        conn.execute("CREATE TABLE customers (date TEXT NOT NULL, customer_email TEXT NOT NULL)")
        conn.execute("INSERT INTO customers(date, customer_email) VALUES ('2026-01-01', 'a@example.com')")
        conn.commit()
    datasource_response = client.post(
        "/api/v1/datasources",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Sensitive SQLite",
            "type": "sqlite",
            "config": {"database_path": str(db_path)},
        },
    )
    datasource_id = datasource_response.json()["id"]

    response = client.post(
        "/api/v1/universal-analysis/run",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question": "分析客户数据",
            "datasource_id": datasource_id,
            "sql": "SELECT customer_email AS metric FROM customers",
            "metric_column": "metric",
        },
    )

    assert response.status_code == 422
    assert "Sensitive column requires masking" in response.text


def test_universal_analysis_run_api_executes_online_search_when_allowed(tmp_path: Path) -> None:
    from unittest import mock
    import pandas as pd
    from app.data.connectors.schemas import DataRetrievalResult

    client, token = create_client_with_user(tmp_path)

    mock_result = DataRetrievalResult(
        source_id="web_search_auto",
        connector_type="web_search",
        query="当下比较火热的游戏",
        frame=pd.DataFrame([
            {
                "title": "某游戏登顶热榜",
                "url": "https://example.cn/hot-game",
                "hotindex": "987654",
                "source": "百度热搜",
                "snippet": "某游戏登顶热榜",
            }
        ]),
    )
    with mock.patch(
        "app.data.connectors.web_search.WebSearchConnector.retrieve",
        return_value=mock_result,
    ):
        response = client.post(
            "/api/v1/universal-analysis/run",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "question": "当下比较火热的游戏",
                "allow_online_search": True,
                "online_search_config": {
                    "provider": "auto",
                    "tianapi_hot_rank_api_key": "tianapi-test-key",
                },
            },
        )

    assert response.status_code == 200
    payload = response.json()
    assert payload["domain_intent"]["domain"] == "gaming"
    assert payload["selected_data_source"]["connector_type"] in ("web_search", "hybrid_retrieval")
    assert payload["data"]["row_count"] == 1
    assert payload["analysis_results"][0]["skill_name"] == "source_grounded_summary"
    assert payload["analysis_results"][0]["evidence"]["sources"][0]["title"] == "某游戏登顶热榜"
    assert payload["chart"]["kind"] == "source_list"
    assert payload["report"]["title"] == "在线搜索数据分析报告"
    assert "某游戏登顶热榜" in payload["report"]["sections"][0]["body"]
    assert "citations" in payload
    assert payload["citations"][0]["url"] == "https://example.cn/hot-game"


def test_universal_analysis_run_api_includes_rag_citations_when_online_search_allowed(tmp_path: Path, monkeypatch) -> None:
    from app.vector_store.milvus_store import MilvusVectorStore

    def fake_search(self, collection_name, vector, *, limit, filters=None):
        assert filters == {"domain": "gaming"}
        return [
            {
                "chunk_id": "gaming-rag-1",
                "document_id": "gaming-knowledge",
                "title": "Game Market Knowledge",
                "content": "游戏热度分析需要结合玩家讨论、榜单与市场数据。",
                "domain": "gaming",
                "source_name": "Game RAG",
                "source_url": "https://example.cn/rag-game",
                "score": 0.89,
                "metadata": {"section_title": "Market"},
            }
        ]

    monkeypatch.setattr(MilvusVectorStore, "search", fake_search)

    from unittest import mock
    import pandas as pd
    from app.data.connectors.schemas import DataRetrievalResult
    mock_ws = DataRetrievalResult(
        source_id="web_search_auto",
        connector_type="web_search",
        query="当下比较火热的游戏",
        frame=pd.DataFrame([
            {"title": "某游戏登顶热榜", "url": "https://example.cn/hot-game", "hotindex": "987654", "source": "热搜榜", "snippet": "热榜"},
        ]),
    )

    client, token = create_client_with_user(tmp_path)

    with mock.patch("app.data.connectors.web_search.WebSearchConnector.retrieve", return_value=mock_ws):
        response = client.post(
            "/api/v1/universal-analysis/run",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "question": "当下比较火热的游戏",
                "allow_online_search": True,
                "online_search_config": {
                    "provider": "auto",
                    "tianapi_hot_rank_api_key": "tianapi-test-key",
                },
            },
        )

    assert response.status_code == 200
    payload = response.json()
    urls = {item["url"] for item in payload["citations"]}
    assert "https://example.cn/hot-game" in urls
    assert "https://example.cn/rag-game" in urls
    assert payload["retrieval_summary"]["sources"]["rag_knowledge_auto"]["row_count"] == 1
    assert "rag.retrieve" in [step["name"] for step in payload["trace"]["steps"]]


def test_universal_analysis_run_api_requires_search_provider_when_online_search_allowed(
    tmp_path: Path,
    monkeypatch,
) -> None:
    monkeypatch.setattr("app.api.v1.universal_analysis._online_search_config", lambda *_: {})
    monkeypatch.setattr("app.vector_store.milvus_store.MilvusVectorStore.search", lambda *_args, **_kwargs: [])
    client, token = create_client_with_user(tmp_path)

    response = client.post(
        "/api/v1/universal-analysis/run",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "question": "当下比较火热的游戏",
            "allow_online_search": True,
        },
    )

    assert response.status_code == 501
    assert "数据为空" in response.text
