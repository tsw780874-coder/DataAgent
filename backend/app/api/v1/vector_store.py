from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.core.config import Settings, get_settings
from app.vector_store import (
    MilvusCollectionManager,
    MilvusConnectionConfig,
    MilvusVectorStore,
    build_default_collection_specs,
)

router = APIRouter(prefix="/vector-store", tags=["vector-store"])


@router.get("/health")
def vector_store_health(
    current_user: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    _require_admin(current_user)
    return _store(settings).health().to_dict()


@router.get("/collections")
def list_vector_store_collections(
    current_user: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> list[dict]:
    _require_admin(current_user)
    return [
        spec.to_dict()
        for spec in build_default_collection_specs(
            vector_dim=settings.embedding_dimension,
            prefix=settings.milvus_collection_prefix,
        )
    ]


@router.post("/collections/init")
def initialize_vector_store_collections(
    current_user: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict:
    _require_admin(current_user)
    manager = MilvusCollectionManager(
        store=_store(settings),
        specs=build_default_collection_specs(
            vector_dim=settings.embedding_dimension,
            prefix=settings.milvus_collection_prefix,
        ),
    )
    return manager.initialize_collections().to_dict()


def _store(settings: Settings) -> MilvusVectorStore:
    return MilvusVectorStore(
        MilvusConnectionConfig(
            uri=settings.milvus_uri,
            token=settings.milvus_token,
            database=settings.milvus_database,
            timeout_seconds=settings.milvus_timeout_seconds,
            use_lite=settings.milvus_use_lite,
        )
    )


def _require_admin(current_user: UserRead) -> None:
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can manage vector store")
