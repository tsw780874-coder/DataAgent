import asyncio
from pathlib import Path

from app.document_processing import DocumentIngestionPipeline, MarkdownDocumentParser, MarkdownTextChunker
from app.embeddings import DeterministicEmbeddingProvider, EmbeddingPipeline


def test_markdown_parser_extracts_front_matter_style_metadata_from_rag_document(tmp_path: Path) -> None:
    document_path = tmp_path / "rag_finance_market.md"
    document_path.write_text(
        """# Financial Analysis Knowledge Base

## Document Metadata
- **Title:** Financial Market Analysis Framework
- **Source:** CFA Institute, Federal Reserve
- **Date:** 2026-07-26
- **Domain:** Finance
- **Keywords:** finance, risk, portfolio
- **Type:** technical_reference

---

## 1. Risk Framework
Value at Risk and stress testing are important tools.
""",
        encoding="utf-8",
    )

    document = MarkdownDocumentParser().parse(document_path)

    assert document.document_id == "rag_finance_market"
    assert document.title == "Financial Market Analysis Framework"
    assert document.domain == "finance"
    assert document.source_name == "CFA Institute, Federal Reserve"
    assert document.document_type == "technical_reference"
    assert document.keywords == ["finance", "risk", "portfolio"]
    assert "Risk Framework" in document.content


def test_markdown_chunker_preserves_section_titles_and_metadata() -> None:
    document = MarkdownDocumentParser().parse_text(
        text="""# Gaming Knowledge Base

## Document Metadata
- **Title:** Game Market Analysis
- **Source:** SteamDB
- **Domain:** Gaming
- **Keywords:** game, steam
- **Type:** industry_reference

## Market
Steam player ranking changes rapidly. Live service games require retention analysis.

## Design
Game design analysis should include onboarding, economy, progression and social systems.
""",
        source_path="rag_gaming.md",
    )

    chunks = MarkdownTextChunker(chunk_size=90, chunk_overlap=20).chunk(document)

    assert len(chunks) >= 2
    assert chunks[0].document_id == "rag_gaming"
    assert chunks[0].domain == "gaming"
    assert chunks[0].source_name == "SteamDB"
    assert chunks[0].chunk_index == 0
    assert chunks[0].content_hash
    assert any("Market" in chunk.section_title for chunk in chunks)


def test_embedding_pipeline_generates_stable_vectors_with_expected_dimension() -> None:
    provider = DeterministicEmbeddingProvider(model_name="bge-m3-local-contract", dimension=8)
    pipeline = EmbeddingPipeline(provider=provider, batch_size=2)

    result = asyncio.run(pipeline.embed_texts(["finance risk", "finance risk", "gaming trend"]))

    assert result.model_name == "bge-m3-local-contract"
    assert len(result.embeddings) == 3
    assert len(result.embeddings[0]) == 8
    assert result.embeddings[0] == result.embeddings[1]
    assert result.embeddings[0] != result.embeddings[2]


def test_document_ingestion_pipeline_outputs_vector_ready_chunks(tmp_path: Path) -> None:
    document_path = tmp_path / "rag_ai_agent_framework.md"
    document_path.write_text(
        """# AI Agent Framework

## Document Metadata
- **Title:** AI Agent Framework
- **Source:** arXiv, GitHub
- **Date:** 2026-07-27
- **Domain:** AI
- **Keywords:** agent, workflow, tool-use
- **Type:** technical_reference

## Architecture
Agent systems combine planning, tool execution, memory and reflection.

## Evaluation
Agent evaluation should measure task success, tool accuracy and answer quality.
""",
        encoding="utf-8",
    )
    pipeline = DocumentIngestionPipeline(
        parser=MarkdownDocumentParser(),
        chunker=MarkdownTextChunker(chunk_size=100, chunk_overlap=15),
        embedding_pipeline=EmbeddingPipeline(provider=DeterministicEmbeddingProvider(dimension=12)),
    )

    result = asyncio.run(pipeline.ingest_paths([document_path]))

    assert result.documents_found == 1
    assert result.documents_parsed == 1
    assert result.chunks_created >= 2
    assert result.chunks_embedded == result.chunks_created
    assert result.records[0].collection_payload["domain"] == "ai"
    assert len(result.records[0].embedding) == 12
    assert result.records[0].collection_payload["metadata_json"]
