from __future__ import annotations

from app.embeddings.schemas import EmbeddingBatchResult, EmbeddingProvider


class EmbeddingPipeline:
    def __init__(self, *, provider: EmbeddingProvider, batch_size: int = 32) -> None:
        if batch_size <= 0:
            raise ValueError("batch_size must be positive")
        self.provider = provider
        self.batch_size = batch_size

    async def embed_texts(self, texts: list[str]) -> EmbeddingBatchResult:
        embeddings: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            batch = texts[start : start + self.batch_size]
            embeddings.extend(await self.provider.embed_texts(batch))
        return EmbeddingBatchResult(
            model_name=self.provider.model_name,
            dimension=self.provider.dimension,
            embeddings=embeddings,
        )
