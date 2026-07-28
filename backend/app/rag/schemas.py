from __future__ import annotations

from dataclasses import asdict, dataclass, field

from pydantic import BaseModel, Field


class RagImportRequest(BaseModel):
    source_path: str = Field(min_length=1, max_length=1024)
    domains: list[str] = Field(default_factory=list)
    dry_run: bool = True


class RagSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    domain: str | None = Field(default=None, max_length=100)
    top_k: int = Field(default=5, ge=1, le=20)


@dataclass(frozen=True)
class RagImportResult:
    status: str
    documents_found: int
    documents_parsed: int
    chunks_created: int
    chunks_embedded: int
    chunks_inserted: int
    collection_name: str
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class RagImportHistoryRecord:
    id: str
    source_path: str
    domains: list[str]
    dry_run: bool
    status: str
    documents_found: int
    documents_parsed: int
    chunks_created: int
    chunks_embedded: int
    chunks_inserted: int
    collection_name: str
    errors: list[str]
    created_by_user_id: str
    created_at: str

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class RagSearchChunk:
    chunk_id: str
    document_id: str
    title: str
    content: str
    domain: str
    source_name: str
    source_url: str
    score: float
    metadata: dict

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class RagSearchResult:
    query: str
    domain: str | None
    top_k: int
    chunks: list[RagSearchChunk]

    def to_dict(self) -> dict:
        return {
            "query": self.query,
            "domain": self.domain,
            "top_k": self.top_k,
            "chunks": [chunk.to_dict() for chunk in self.chunks],
        }
