from pathlib import Path
import asyncio

import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import create_app
from app.rag.import_service import RagImportService
from app.rag.schemas import RagImportRequest
from app.rag.scanner import RagDocumentScanner
from app.rag.search_service import RagSearchService


class FakeVectorStore:
    def __init__(self) -> None:
        self.inserted: list[tuple[str, list[dict]]] = []

    def insert(self, collection_name: str, rows: list[dict]) -> int:
        self.inserted.append((collection_name, rows))
        return len(rows)

    def search(self, collection_name: str, vector: list[float], *, limit: int, filters: dict[str, str] | None = None) -> list[dict]:
        rows = [
            {
                "chunk_id": "finance-chunk-1",
                "document_id": "finance-doc",
                "title": "Finance Knowledge",
                "content": "Real market trend analysis knowledge.",
                "domain": "finance",
                "source_name": "Official Source",
                "source_url": "https://example.org/finance",
                "score": 0.91,
                "metadata": {"section_title": "Trend"},
            },
            {
                "chunk_id": "gaming-chunk-1",
                "document_id": "gaming-doc",
                "title": "Gaming Knowledge",
                "content": "Real game market ranking knowledge.",
                "domain": "gaming",
                "source_name": "Official Source",
                "source_url": "https://example.org/gaming",
                "score": 0.83,
                "metadata": {"section_title": "Ranking"},
            },
        ]
        if filters and filters.get("domain"):
            rows = [row for row in rows if row["domain"] == filters["domain"]]
        return rows[:limit]


def _write_rag_doc(path: Path, *, domain: str = "Finance") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"""# Knowledge Base

## Document Metadata
- **Title:** Domain Knowledge
- **Source:** Official Source
- **Date:** 2026-07-27
- **Domain:** {domain}
- **Keywords:** market, analysis
- **Type:** technical_reference

## Framework
Real knowledge supports grounded analysis.
""",
        encoding="utf-8",
    )


def test_rag_document_scanner_discovers_markdown_documents_by_domain(tmp_path: Path) -> None:
    _write_rag_doc(tmp_path / "knowledge" / "finance" / "rag_finance.md", domain="Finance")
    _write_rag_doc(tmp_path / "knowledge" / "gaming" / "rag_gaming.md", domain="Gaming")

    scanner = RagDocumentScanner(root_path=tmp_path)

    assert [path.name for path in scanner.scan(domains=["finance"])] == ["rag_finance.md"]
    assert len(scanner.scan()) == 2


def test_rag_import_service_dry_run_does_not_write_vector_store(tmp_path: Path) -> None:
    _write_rag_doc(tmp_path / "knowledge" / "finance" / "rag_finance.md")
    store = FakeVectorStore()
    service = RagImportService(vector_store=store, collection_name="test_rag", embedding_dimension=8, embedding_provider="deterministic")

    result = asyncio.run(service.import_documents(RagImportRequest(source_path=str(tmp_path), dry_run=True)))

    assert result.status == "dry_run"
    assert result.documents_found == 1
    assert result.chunks_created >= 1
    assert result.chunks_inserted == 0
    assert store.inserted == []


def test_rag_import_service_inserts_vector_ready_records_when_not_dry_run(tmp_path: Path) -> None:
    _write_rag_doc(tmp_path / "knowledge" / "finance" / "rag_finance.md")
    store = FakeVectorStore()
    service = RagImportService(vector_store=store, collection_name="test_rag", embedding_dimension=8, embedding_provider="deterministic")

    result = asyncio.run(service.import_documents(RagImportRequest(source_path=str(tmp_path), dry_run=False)))

    assert result.status == "success"
    assert result.chunks_inserted == result.chunks_created
    assert store.inserted[0][0] == "test_rag"
    assert store.inserted[0][1][0]["domain"] == "finance"
    assert len(store.inserted[0][1][0]["embedding"]) == 8


def test_rag_search_service_returns_structured_domain_filtered_chunks() -> None:
    store = FakeVectorStore()
    service = RagSearchService(vector_store=store, collection_name="test_rag", embedding_dimension=8)

    result = asyncio.run(service.search(query="新能源股票趋势", domain="finance", top_k=3))

    assert result.query == "新能源股票趋势"
    assert result.domain == "finance"
    assert result.top_k == 3
    assert len(result.chunks) == 1
    assert result.chunks[0].chunk_id == "finance-chunk-1"
    assert result.chunks[0].score == 0.91
    assert result.chunks[0].source_url == "https://example.org/finance"


def _client_with_admin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[TestClient, str]:
    get_settings.cache_clear()
    monkeypatch.setenv("DATAAGENT_AUTH_DATABASE_PATH", str(tmp_path / "auth.sqlite3"))
    monkeypatch.setenv("DATAAGENT_APP_STATE_DATABASE_PATH", str(tmp_path / "state.sqlite3"))
    monkeypatch.setenv("DATAAGENT_FILE_IMPORT_ALLOWED_ROOTS", str(tmp_path))
    monkeypatch.setenv("DATAAGENT_JWT_SECRET", "test-secret-for-rag-import-api")
    monkeypatch.setenv("DATAAGENT_EMBEDDING_PROVIDER", "deterministic")
    monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_USERNAME", "ragadmin")
    monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_EMAIL", "ragadmin@example.com")
    monkeypatch.setenv("DATAAGENT_BOOTSTRAP_ADMIN_PASSWORD", "Secure123!")
    client = TestClient(create_app())
    login = client.post("/api/v1/auth/login", json={"usernameOrEmail": "ragadmin", "password": "Secure123!"})
    return client, login.json()["accessToken"]


def test_rag_import_api_supports_admin_dry_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rag_root = tmp_path / "rag"
    _write_rag_doc(rag_root / "knowledge" / "finance" / "rag_finance.md")
    client, token = _client_with_admin(tmp_path, monkeypatch)

    response = client.post(
        "/api/v1/rag/import",
        headers={"Authorization": f"Bearer {token}"},
        json={"source_path": str(rag_root), "domains": ["finance"], "dry_run": True},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "dry_run"
    assert payload["documents_found"] == 1
    assert payload["chunks_inserted"] == 0


def test_rag_import_api_rejects_path_outside_allowed_roots(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    outside_root = tmp_path.parent / f"{tmp_path.name}-outside-rag"
    _write_rag_doc(outside_root / "knowledge" / "finance" / "rag_finance.md")
    client, token = _client_with_admin(tmp_path, monkeypatch)

    response = client.post(
        "/api/v1/rag/import",
        headers={"Authorization": f"Bearer {token}"},
        json={"source_path": str(outside_root), "domains": ["finance"], "dry_run": True},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "RAG import path is outside allowed roots"


def test_rag_import_api_persists_import_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    rag_root = tmp_path / "rag"
    _write_rag_doc(rag_root / "knowledge" / "finance" / "rag_finance.md")
    client, token = _client_with_admin(tmp_path, monkeypatch)

    import_response = client.post(
        "/api/v1/rag/import",
        headers={"Authorization": f"Bearer {token}"},
        json={"source_path": str(rag_root), "domains": ["finance"], "dry_run": True},
    )
    assert import_response.status_code == 200

    history_response = client.get("/api/v1/rag/imports", headers={"Authorization": f"Bearer {token}"})

    assert history_response.status_code == 200
    history = history_response.json()
    assert len(history) == 1
    assert history[0]["status"] == "dry_run"
    assert history[0]["source_path"] == str(rag_root)
    assert history[0]["domains"] == ["finance"]
    assert history[0]["documents_found"] == 1
    assert history[0]["chunks_inserted"] == 0
    assert history[0]["created_by_user_id"]


def test_rag_search_api_returns_structured_chunks(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.api.v1.rag import get_rag_search_service

    client, token = _client_with_admin(tmp_path, monkeypatch)
    client.app.dependency_overrides[get_rag_search_service] = lambda: RagSearchService(
        vector_store=FakeVectorStore(),
        collection_name="test_rag",
        embedding_dimension=8,
    )

    response = client.post(
        "/api/v1/rag/search",
        headers={"Authorization": f"Bearer {token}"},
        json={"query": "新能源股票趋势", "domain": "finance", "top_k": 3},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["query"] == "新能源股票趋势"
    assert payload["domain"] == "finance"
    assert payload["top_k"] == 3
    assert len(payload["chunks"]) == 1
    assert payload["chunks"][0]["chunk_id"] == "finance-chunk-1"
    assert payload["chunks"][0]["source_url"] == "https://example.org/finance"
