from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class CollectionName(StrEnum):
    RAG_KNOWLEDGE_CHUNKS = "rag_knowledge_chunks"
    ENTERPRISE_DOCUMENT_CHUNKS = "enterprise_document_chunks"
    ANALYSIS_MEMORY_CHUNKS = "analysis_memory_chunks"


@dataclass(frozen=True)
class MilvusConnectionConfig:
    uri: str = "http://localhost:19530"
    token: str = ""
    database: str = "default"
    timeout_seconds: float = 5.0
    use_lite: bool = False

    @property
    def effective_uri(self) -> str:
        """Return local DB path if milvus-lite mode, otherwise server URI."""
        if self.use_lite:
            from pathlib import Path
            lite_path = Path(self.uri)
            lite_path.parent.mkdir(parents=True, exist_ok=True)
            return str(lite_path.resolve())
        return self.uri

    def safe_dict(self) -> dict[str, Any]:
        return {
            "uri": self.uri,
            "database": self.database,
            "token_configured": bool(self.token),
            "timeout_seconds": self.timeout_seconds,
        }


@dataclass(frozen=True)
class CollectionFieldSpec:
    name: str
    data_type: str
    description: str = ""
    max_length: int | None = None
    is_primary: bool = False
    auto_id: bool = False
    nullable: bool = True

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CollectionSpec:
    logical_name: CollectionName
    name: str
    description: str
    vector_field: str
    vector_dim: int
    metric_type: str = "COSINE"
    index_type: str = "HNSW"
    fields: list[CollectionFieldSpec] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "logical_name": self.logical_name.value,
            "name": self.name,
            "description": self.description,
            "vector_field": self.vector_field,
            "vector_dim": self.vector_dim,
            "metric_type": self.metric_type,
            "index_type": self.index_type,
            "fields": [field.to_dict() for field in self.fields],
        }


@dataclass(frozen=True)
class CollectionInitResult:
    created: list[str]
    existing: list[str]
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class VectorStoreHealth:
    status: str
    config: dict[str, Any]
    message: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
