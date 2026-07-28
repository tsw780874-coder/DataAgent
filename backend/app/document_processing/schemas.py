from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ParsedDocument:
    document_id: str
    title: str
    content: str
    source_path: str
    domain: str = "general"
    sub_domain: str = ""
    source_name: str = ""
    source_url: str = ""
    document_type: str = "knowledge"
    language: str = "zh-cn"
    keywords: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    document_id: str
    title: str
    section_title: str
    content: str
    content_hash: str
    chunk_index: int
    token_count: int
    source_path: str
    domain: str
    sub_domain: str = ""
    source_name: str = ""
    source_url: str = ""
    document_type: str = "knowledge"
    language: str = "zh-cn"
    keywords: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def metadata_payload(self) -> dict[str, Any]:
        return {
            **self.metadata,
            "keywords": self.keywords,
            "section_title": self.section_title,
            "source_path": self.source_path,
        }


@dataclass(frozen=True)
class EmbeddedChunkRecord:
    chunk: DocumentChunk
    embedding: list[float]
    collection_payload: dict[str, Any]


@dataclass(frozen=True)
class DocumentIngestionResult:
    documents_found: int
    documents_parsed: int
    chunks_created: int
    chunks_embedded: int
    records: list[EmbeddedChunkRecord]
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["records"] = [
            {
                "chunk_id": record.chunk.chunk_id,
                "document_id": record.chunk.document_id,
                "embedding_dim": len(record.embedding),
                "collection_payload": record.collection_payload,
            }
            for record in self.records
        ]
        return payload


def document_id_from_path(path: str | Path) -> str:
    return Path(path).stem
