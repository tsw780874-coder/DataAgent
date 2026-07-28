from app.document_processing import DocumentIngestionPipeline, MarkdownDocumentParser, MarkdownTextChunker
from app.embeddings import BGEProvider, DeterministicEmbeddingProvider, EmbeddingPipeline
from app.embeddings.schemas import EmbeddingProvider


def _create_embedding_provider(*, provider_name: str, embedding_dimension: int) -> EmbeddingProvider:
    if provider_name == "bge":
        return BGEProvider(model_name="BAAI/bge-small-zh-v1.5", dimension=embedding_dimension)
    # default: deterministic (SHA256-based, for CI / offline dev)
    return DeterministicEmbeddingProvider(model_name="deterministic-local-dev", dimension=embedding_dimension)


def build_rag_ingestion_pipeline(
    *,
    embedding_dimension: int = 1024,
    embedding_provider: str = "deterministic",
) -> DocumentIngestionPipeline:
    return DocumentIngestionPipeline(
        parser=MarkdownDocumentParser(),
        chunker=MarkdownTextChunker(chunk_size=1200, chunk_overlap=150),
        embedding_pipeline=EmbeddingPipeline(
            provider=_create_embedding_provider(
                provider_name=embedding_provider,
                embedding_dimension=embedding_dimension,
            )
        ),
    )


# Keep backward-compatible default
build_default_rag_ingestion_pipeline = build_rag_ingestion_pipeline
