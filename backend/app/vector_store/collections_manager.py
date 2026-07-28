from __future__ import annotations

from app.vector_store.milvus_store import MilvusStoreProtocol
from app.vector_store.schemas import CollectionInitResult, CollectionSpec


class MilvusCollectionManager:
    def __init__(self, *, store: MilvusStoreProtocol, specs: list[CollectionSpec]) -> None:
        self.store = store
        self.specs = specs

    def initialize_collections(self) -> CollectionInitResult:
        created: list[str] = []
        existing: list[str] = []
        errors: list[str] = []
        for spec in self.specs:
            try:
                if self.store.has_collection(spec.name):
                    existing.append(spec.name)
                    continue
                self.store.create_collection(spec)
                created.append(spec.name)
            except Exception as exc:  # noqa: BLE001 - aggregate per-collection initialization errors.
                errors.append(f"{spec.name}: {exc}")
        return CollectionInitResult(created=created, existing=existing, errors=errors)
