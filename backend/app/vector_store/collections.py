from __future__ import annotations

from app.vector_store.schemas import CollectionFieldSpec, CollectionName, CollectionSpec


def build_default_collection_specs(*, vector_dim: int, prefix: str = "dataagent") -> list[CollectionSpec]:
    normalized_prefix = prefix.strip("_") or "dataagent"
    return [
        CollectionSpec(
            logical_name=CollectionName.RAG_KNOWLEDGE_CHUNKS,
            name=f"{normalized_prefix}_rag_knowledge_chunks",
            description="Multi-domain RAG knowledge chunks for industry, academic and official knowledge retrieval.",
            vector_field="embedding",
            vector_dim=vector_dim,
            fields=[
                _id_field(),
                _varchar("chunk_id", 128, nullable=False),
                _varchar("document_id", 256, nullable=False),
                _varchar("domain", 64, nullable=False),
                _varchar("sub_domain", 128),
                _varchar("title", 512),
                _varchar("source_name", 256),
                _varchar("source_url", 1024),
                _varchar("document_type", 128),
                _varchar("language", 32),
                _text("content"),
                _varchar("content_hash", 128, nullable=False),
                CollectionFieldSpec(name="chunk_index", data_type="int64", nullable=False),
                CollectionFieldSpec(name="token_count", data_type="int64"),
                _varchar("created_at", 64),
                _varchar("updated_at", 64),
                _text("metadata_json"),
                CollectionFieldSpec(name="embedding", data_type="float_vector", nullable=False),
            ],
        ),
        CollectionSpec(
            logical_name=CollectionName.ENTERPRISE_DOCUMENT_CHUNKS,
            name=f"{normalized_prefix}_enterprise_document_chunks",
            description="Permission-filtered enterprise document chunks for internal document retrieval.",
            vector_field="embedding",
            vector_dim=vector_dim,
            fields=[
                _id_field(),
                _varchar("chunk_id", 128, nullable=False),
                _varchar("tenant_id", 128, nullable=False),
                _varchar("owner_user_id", 128),
                _varchar("document_id", 256, nullable=False),
                _varchar("document_name", 512),
                _varchar("document_type", 128),
                _varchar("department", 128),
                _varchar("domain", 64),
                _varchar("access_level", 64, nullable=False),
                _text("content"),
                _varchar("content_hash", 128, nullable=False),
                CollectionFieldSpec(name="chunk_index", data_type="int64", nullable=False),
                CollectionFieldSpec(name="token_count", data_type="int64"),
                _varchar("source_path", 1024),
                _text("metadata_json"),
                _varchar("created_at", 64),
                _varchar("updated_at", 64),
                CollectionFieldSpec(name="embedding", data_type="float_vector", nullable=False),
            ],
        ),
        CollectionSpec(
            logical_name=CollectionName.ANALYSIS_MEMORY_CHUNKS,
            name=f"{normalized_prefix}_analysis_memory_chunks",
            description="Historical analysis memory chunks for session, task and user preference retrieval.",
            vector_field="embedding",
            vector_dim=vector_dim,
            fields=[
                _id_field(),
                _varchar("memory_id", 128, nullable=False),
                _varchar("user_id", 128, nullable=False),
                _varchar("session_id", 128),
                _varchar("task_id", 128),
                _varchar("domain", 64),
                _varchar("intent", 128),
                _text("question"),
                _text("answer_summary"),
                _text("content"),
                _varchar("memory_type", 64),
                CollectionFieldSpec(name="importance_score", data_type="float"),
                _varchar("created_at", 64),
                _varchar("updated_at", 64),
                _text("metadata_json"),
                CollectionFieldSpec(name="embedding", data_type="float_vector", nullable=False),
            ],
        ),
    ]


def _id_field() -> CollectionFieldSpec:
    return CollectionFieldSpec(name="id", data_type="varchar", max_length=128, is_primary=True, nullable=False)


def _varchar(name: str, max_length: int, *, nullable: bool = True) -> CollectionFieldSpec:
    return CollectionFieldSpec(name=name, data_type="varchar", max_length=max_length, nullable=nullable)


def _text(name: str) -> CollectionFieldSpec:
    return CollectionFieldSpec(name=name, data_type="varchar", max_length=8192)
