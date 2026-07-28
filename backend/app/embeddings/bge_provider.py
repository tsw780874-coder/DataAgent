"""BGE (BAAI General Embedding) semantic embedding provider.

Replaces DeterministicEmbeddingProvider for production RAG retrieval.
Supports bge-small-zh-v1.5 (fast/light) and bge-large-zh-v1.5 (accurate/heavy).
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from app.embeddings.schemas import EmbeddingProvider

logger = logging.getLogger(__name__)

_MODEL_CACHE: dict[str, Any] = {}


class BGEProvider(EmbeddingProvider):
    """Semantic embedding via BAAI/bge-*-zh-v1.5 models.

    Lazy-loads the model on first use so the app can start without the
    heavy dependency. Falls back to CPU inference automatically.
    """

    def __init__(
        self,
        *,
        model_name: str = "BAAI/bge-small-zh-v1.5",
        dimension: int = 512,
        device: str | None = None,
        local_model_path: str | None = None,
    ) -> None:
        self.model_name = model_name
        self.dimension = dimension
        self._device = device
        # Auto-detect local ModelScope download
        if local_model_path is None:
            from pathlib import Path
            _default_local = Path("data/models/models/BAAI--bge-small-zh-v1.5/snapshots/master")
            if _default_local.exists():
                local_model_path = str(_default_local.resolve())
        self._local_path = local_model_path

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        model = self._get_model()
        embeddings = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return [vec.tolist() for vec in embeddings]

    def _get_model(self) -> Any:
        cache_key = self.model_name
        if cache_key in _MODEL_CACHE:
            return _MODEL_CACHE[cache_key]

        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError(
                "sentence-transformers is required for BGE embedding. "
                "Install it with: pip install sentence-transformers"
            ) from exc

        model_ref = self._local_path or self.model_name
        device = self._device or "cpu"
        logger.info("Loading BGE model: %s (device=%s)", model_ref, device)

        model = SentenceTransformer(model_ref, device=device)
        _MODEL_CACHE[cache_key] = model
        return model
