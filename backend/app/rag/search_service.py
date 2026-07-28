from __future__ import annotations

from app.embeddings import BGEProvider, DeterministicEmbeddingProvider, EmbeddingPipeline
from app.embeddings.schemas import EmbeddingProvider
from app.rag.schemas import RagSearchChunk, RagSearchResult
from app.vector_store import MilvusStoreProtocol


class RagSearchService:
    def __init__(
        self,
        *,
        vector_store: MilvusStoreProtocol,
        collection_name: str,
        embedding_dimension: int,
        embedding_provider: str = "deterministic",
    ) -> None:
        self.vector_store = vector_store
        self.collection_name = collection_name
        self.embedding_dimension = embedding_dimension
        self._provider_name = embedding_provider

    async def search(self, *, query: str, domain: str | None = None, top_k: int = 5) -> RagSearchResult:
        provider = self._create_provider()
        embedding_result = await EmbeddingPipeline(provider=provider).embed_texts([query])
        filters = {"domain": domain.lower()} if domain else None
        rows = self.vector_store.search(
            self.collection_name,
            embedding_result.embeddings[0],
            limit=top_k,
            filters=filters,
        )
        chunks = [self._row_to_chunk(row) for row in rows]
        return RagSearchResult(query=query, domain=domain, top_k=top_k, chunks=chunks)

    def _create_provider(self) -> EmbeddingProvider:
        if self._provider_name == "bge":
            return BGEProvider(model_name="BAAI/bge-small-zh-v1.5", dimension=self.embedding_dimension)
        return DeterministicEmbeddingProvider(model_name="deterministic-local-dev", dimension=self.embedding_dimension)

    def _row_to_chunk(self, row: dict) -> RagSearchChunk:
        return RagSearchChunk(
            chunk_id=str(row.get("chunk_id", "")),
            document_id=str(row.get("document_id", "")),
            title=str(row.get("title", "")),
            content=str(row.get("content", "")),
            domain=str(row.get("domain", "")),
            source_name=str(row.get("source_name", "")),
            source_url=str(row.get("source_url", "")),
            score=float(row.get("score", 0.0) or 0.0),
            metadata=dict(row.get("metadata") or {}),
        )
