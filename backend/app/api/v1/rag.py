from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.v1.auth import get_current_user
from app.api.dependencies import get_file_whitelist
from app.auth.schemas import UserRead
from app.core.config import Settings, get_settings
from app.rag import (
    RagImportHistoryService,
    RagImportRequest,
    RagImportService,
    RagSearchRequest,
    RagSearchService,
    SQLiteRagImportHistoryStore,
)
from app.vector_store import CollectionName, MilvusConnectionConfig, MilvusVectorStore, build_default_collection_specs
from app.security.file_whitelist import FilePathWhitelist

router = APIRouter(prefix="/rag", tags=["rag"])


def _rag_collection_name(settings: Settings) -> str:
    return next(
        spec.name
        for spec in build_default_collection_specs(
            vector_dim=settings.embedding_dimension,
            prefix=settings.milvus_collection_prefix,
        )
        if spec.logical_name == CollectionName.RAG_KNOWLEDGE_CHUNKS
    )


def get_rag_search_service(settings: Settings = Depends(get_settings)) -> RagSearchService:
    return RagSearchService(
        vector_store=MilvusVectorStore(
            MilvusConnectionConfig(
                uri=settings.milvus_uri,
                token=settings.milvus_token,
                database=settings.milvus_database,
                timeout_seconds=settings.milvus_timeout_seconds,
                use_lite=settings.milvus_use_lite,
            )
        ),
        collection_name=_rag_collection_name(settings),
        embedding_dimension=settings.embedding_dimension,
        embedding_provider=settings.embedding_provider,
    )


@router.post("/import")
async def import_rag_documents(
    request: RagImportRequest,
    current_user: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    file_whitelist: FilePathWhitelist = Depends(get_file_whitelist),
) -> dict:
    _require_admin(current_user)
    if not file_whitelist.is_allowed(request.source_path):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="RAG import path is outside allowed roots",
        )
    collection_name = _rag_collection_name(settings)
    service = RagImportService(
        vector_store=MilvusVectorStore(
            MilvusConnectionConfig(
                uri=settings.milvus_uri,
                token=settings.milvus_token,
                database=settings.milvus_database,
                timeout_seconds=settings.milvus_timeout_seconds,
                use_lite=settings.milvus_use_lite,
            )
        ),
        collection_name=collection_name,
        embedding_dimension=settings.embedding_dimension,
        embedding_provider=settings.embedding_provider,
    )
    result = await service.import_documents(request)
    RagImportHistoryService(
        store=SQLiteRagImportHistoryStore(settings.app_state_database_path),
    ).record_import(request=request, result=result, created_by_user_id=current_user.id)
    return result.to_dict()


@router.get("/imports")
def list_rag_import_history(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> list[dict]:
    _require_admin(current_user)
    records = RagImportHistoryService(
        store=SQLiteRagImportHistoryStore(settings.app_state_database_path),
    ).list_imports(limit=limit)
    return [record.to_dict() for record in records]


@router.post("/search")
async def search_rag_knowledge(
    request: RagSearchRequest,
    _: UserRead = Depends(get_current_user),
    service: RagSearchService = Depends(get_rag_search_service),
) -> dict:
    return (await service.search(query=request.query, domain=request.domain, top_k=request.top_k)).to_dict()


def _require_admin(current_user: UserRead) -> None:
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can import RAG documents")
