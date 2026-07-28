from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from app.rag.schemas import RagImportHistoryRecord, RagImportRequest, RagImportResult
from app.rag.store import InMemoryRagImportHistoryStore, SQLiteRagImportHistoryStore


RagImportHistoryStore = InMemoryRagImportHistoryStore | SQLiteRagImportHistoryStore


class RagImportHistoryService:
    def __init__(self, *, store: RagImportHistoryStore) -> None:
        self.store = store

    def record_import(
        self,
        *,
        request: RagImportRequest,
        result: RagImportResult,
        created_by_user_id: str,
    ) -> RagImportHistoryRecord:
        record = RagImportHistoryRecord(
            id=str(uuid4()),
            source_path=request.source_path,
            domains=request.domains,
            dry_run=request.dry_run,
            status=result.status,
            documents_found=result.documents_found,
            documents_parsed=result.documents_parsed,
            chunks_created=result.chunks_created,
            chunks_embedded=result.chunks_embedded,
            chunks_inserted=result.chunks_inserted,
            collection_name=result.collection_name,
            errors=result.errors,
            created_by_user_id=created_by_user_id,
            created_at=datetime.now(UTC).isoformat(),
        )
        self.store.save(record)
        return record

    def list_imports(self, *, limit: int = 50) -> list[RagImportHistoryRecord]:
        return self.store.list(limit=limit)
