from __future__ import annotations

import json
from pathlib import Path

from app.document_processing.chunker import MarkdownTextChunker
from app.document_processing.parser import MarkdownDocumentParser
from app.document_processing.schemas import DocumentIngestionResult, EmbeddedChunkRecord
from app.embeddings import EmbeddingPipeline


class DocumentIngestionPipeline:
    def __init__(
        self,
        *,
        parser: MarkdownDocumentParser,
        chunker: MarkdownTextChunker,
        embedding_pipeline: EmbeddingPipeline,
    ) -> None:
        self.parser = parser
        self.chunker = chunker
        self.embedding_pipeline = embedding_pipeline

    async def ingest_paths(self, paths: list[Path]) -> DocumentIngestionResult:
        records: list[EmbeddedChunkRecord] = []
        errors: list[str] = []
        documents_parsed = 0
        chunks = []
        for path in paths:
            try:
                document = self.parser.parse(path)
                documents_parsed += 1
                chunks.extend(self.chunker.chunk(document))
            except Exception as exc:  # noqa: BLE001 - keep batch ingestion resumable.
                errors.append(f"{path}: {exc}")

        embedding_result = await self.embedding_pipeline.embed_texts([chunk.content for chunk in chunks]) if chunks else None
        if embedding_result:
            for chunk, embedding in zip(chunks, embedding_result.embeddings, strict=True):
                records.append(
                    EmbeddedChunkRecord(
                        chunk=chunk,
                        embedding=embedding,
                        collection_payload=_collection_payload(chunk, embedding),
                    )
                )

        return DocumentIngestionResult(
            documents_found=len(paths),
            documents_parsed=documents_parsed,
            chunks_created=len(chunks),
            chunks_embedded=len(records),
            records=records,
            errors=errors,
        )


def _collection_payload(chunk, embedding: list[float]) -> dict:
    return {
        "id": chunk.chunk_id,
        "chunk_id": chunk.chunk_id,
        "document_id": chunk.document_id,
        "domain": chunk.domain,
        "sub_domain": chunk.sub_domain,
        "title": chunk.title,
        "source_name": chunk.source_name,
        "source_url": chunk.source_url,
        "document_type": chunk.document_type,
        "language": chunk.language,
        "content": chunk.content,
        "content_hash": chunk.content_hash,
        "chunk_index": chunk.chunk_index,
        "token_count": chunk.token_count,
        "metadata_json": json.dumps(chunk.metadata_payload(), ensure_ascii=False),
        "embedding": embedding,
    }
