from app.vector_store import (
    CollectionName,
    MilvusCollectionManager,
    MilvusConnectionConfig,
    build_default_collection_specs,
)


class FakeMilvusStore:
    def __init__(self) -> None:
        self.created: list[str] = []
        self.existing: set[str] = set()

    def has_collection(self, name: str) -> bool:
        return name in self.existing

    def create_collection(self, spec) -> None:
        self.created.append(spec.name)
        self.existing.add(spec.name)


def test_default_collection_specs_are_multi_domain_and_metadata_filterable() -> None:
    specs = build_default_collection_specs(vector_dim=1024, prefix="dataagent")

    assert [spec.name for spec in specs] == [
        "dataagent_rag_knowledge_chunks",
        "dataagent_enterprise_document_chunks",
        "dataagent_analysis_memory_chunks",
    ]
    rag = specs[0]
    assert rag.logical_name == CollectionName.RAG_KNOWLEDGE_CHUNKS
    assert rag.vector_field == "embedding"
    assert rag.vector_dim == 1024
    assert {"domain", "sub_domain", "source_url", "metadata_json", "content"} <= {field.name for field in rag.fields}

    enterprise = specs[1]
    assert {"tenant_id", "owner_user_id", "access_level"} <= {field.name for field in enterprise.fields}

    memory = specs[2]
    assert {"user_id", "session_id", "task_id", "importance_score"} <= {field.name for field in memory.fields}


def test_milvus_connection_config_masks_secret_token() -> None:
    config = MilvusConnectionConfig(uri="http://localhost:19530", token="secret-token", database="default")

    safe = config.safe_dict()

    assert safe == {
        "uri": "http://localhost:19530",
        "database": "default",
        "token_configured": True,
        "timeout_seconds": 5.0,
    }
    assert "secret-token" not in str(safe)


def test_collection_manager_initializes_missing_collections_idempotently() -> None:
    store = FakeMilvusStore()
    manager = MilvusCollectionManager(store=store, specs=build_default_collection_specs(vector_dim=768, prefix="test"))

    first = manager.initialize_collections()
    second = manager.initialize_collections()

    assert first.created == [
        "test_rag_knowledge_chunks",
        "test_enterprise_document_chunks",
        "test_analysis_memory_chunks",
    ]
    assert first.existing == []
    assert second.created == []
    assert second.existing == [
        "test_rag_knowledge_chunks",
        "test_enterprise_document_chunks",
        "test_analysis_memory_chunks",
    ]
