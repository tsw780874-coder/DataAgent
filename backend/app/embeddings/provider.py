from __future__ import annotations

import hashlib
import math

from app.embeddings.schemas import EmbeddingProvider


class DeterministicEmbeddingProvider(EmbeddingProvider):
    """Deterministic local embedding provider for tests and offline development.

    It is not a semantic embedding model. Production retrieval should use the
    BGE provider added in the next phase, but this provider keeps the pipeline
    executable without network/model dependencies.
    """

    def __init__(self, *, model_name: str = "deterministic-local", dimension: int = 1024) -> None:
        if dimension <= 0:
            raise ValueError("embedding dimension must be positive")
        self.model_name = model_name
        self.dimension = dimension

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def _embed(self, text: str) -> list[float]:
        values: list[float] = []
        counter = 0
        while len(values) < self.dimension:
            digest = hashlib.sha256(f"{counter}:{text}".encode("utf-8")).digest()
            for byte in digest:
                values.append((byte / 255.0) * 2.0 - 1.0)
                if len(values) == self.dimension:
                    break
            counter += 1
        norm = math.sqrt(sum(value * value for value in values)) or 1.0
        return [round(value / norm, 8) for value in values]
