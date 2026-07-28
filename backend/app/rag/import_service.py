from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException, status

from app.rag.pipeline_factory import build_rag_ingestion_pipeline
from app.rag.scanner import RagDocumentScanner
from app.rag.schemas import RagImportRequest, RagImportResult
from app.vector_store import MilvusStoreProtocol


class RagImportService:
    def __init__(self, *, vector_store: MilvusStoreProtocol, collection_name: str, embedding_dimension: int, embedding_provider: str = "bge") -> None:
        self.vector_store = vector_store
        self.collection_name = collection_name
        self.embedding_dimension = embedding_dimension
        self.embedding_provider = embedding_provider

    async def import_documents(self, request: RagImportRequest) -> RagImportResult:
        root = Path(request.source_path)
        if not root.exists():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="RAG source_path does not exist")
        paths = RagDocumentScanner(root_path=root).scan(domains=request.domains)
        ingestion = await build_rag_ingestion_pipeline(
            embedding_dimension=self.embedding_dimension,
            embedding_provider=self.embedding_provider,
        ).ingest_paths(paths)
        rows = [record.collection_payload for record in ingestion.records]
        inserted = 0
        errors = list(ingestion.errors)
        result_status = "dry_run" if request.dry_run else "success"
        if not request.dry_run and rows:
            try:
                inserted = self.vector_store.insert(self.collection_name, rows)
            except Exception as exc:  # noqa: BLE001 - return degraded import result, don't crash API.
                result_status = "degraded"
                errors.append(str(exc))
        return RagImportResult(
            status=result_status,
            documents_found=ingestion.documents_found,
            documents_parsed=ingestion.documents_parsed,
            chunks_created=ingestion.chunks_created,
            chunks_embedded=ingestion.chunks_embedded,
            chunks_inserted=inserted,
            collection_name=self.collection_name,
            errors=errors,
        )
