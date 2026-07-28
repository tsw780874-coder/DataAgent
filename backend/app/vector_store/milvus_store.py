from __future__ import annotations

from typing import Any, Protocol

from app.vector_store.errors import MilvusClientUnavailable, VectorStoreError
from app.vector_store.schemas import CollectionSpec, MilvusConnectionConfig, VectorStoreHealth


class MilvusStoreProtocol(Protocol):
    def health(self) -> VectorStoreHealth:
        ...

    def has_collection(self, name: str) -> bool:
        ...

    def create_collection(self, spec: CollectionSpec) -> None:
        ...

    def insert(self, collection_name: str, rows: list[dict]) -> int:
        ...

    def search(self, collection_name: str, vector: list[float], *, limit: int, filters: dict[str, str] | None = None) -> list[dict]:
        ...


class MilvusVectorStore:
    """Thin adapter around pymilvus MilvusClient.

    Importing pymilvus is intentionally lazy so the DataAgent backend can boot
    in local/dev environments before Milvus is installed or started.
    """

    def __init__(self, config: MilvusConnectionConfig) -> None:
        self.config = config
        self._client: Any | None = None

    def health(self) -> VectorStoreHealth:
        try:
            client = self._get_client()
            collections = client.list_collections()
        except Exception as exc:  # noqa: BLE001 - returned as degraded health, not re-raised to API callers.
            return VectorStoreHealth(
                status="degraded",
                config=self.config.safe_dict(),
                message=str(exc),
            )
        return VectorStoreHealth(
            status="ok",
            config=self.config.safe_dict(),
            message=f"Milvus reachable; collections={len(collections)}",
        )

    def has_collection(self, name: str) -> bool:
        try:
            return bool(self._get_client().has_collection(collection_name=name))
        except TypeError:
            return bool(self._get_client().has_collection(name))
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(str(exc)) from exc

    def create_collection(self, spec: CollectionSpec) -> None:
        client = self._get_client()
        schema = self._create_schema(client, spec)
        index_params = self._create_index_params(client, spec)
        try:
            client.create_collection(collection_name=spec.name, schema=schema, index_params=index_params)
        except TypeError:
            client.create_collection(collection_name=spec.name, dimension=spec.vector_dim)

    def insert(self, collection_name: str, rows: list[dict]) -> int:
        if not rows:
            return 0
        try:
            result = self._get_client().insert(collection_name=collection_name, data=rows)
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(str(exc)) from exc
        # Ensure collection is loaded after insert for immediate search
        try:
            self._get_client().load_collection(collection_name)
        except Exception:
            pass
        if isinstance(result, dict):
            return int(result.get("insert_count") or result.get("inserted_count") or len(rows))
        return len(rows)

    def search(self, collection_name: str, vector: list[float], *, limit: int, filters: dict[str, str] | None = None) -> list[dict]:
        expression = self._build_filter_expression(filters)
        try:
            self._get_client().load_collection(collection_name)
        except Exception:
            pass
        try:
            result = self._get_client().search(
                collection_name=collection_name,
                data=[vector],
                limit=limit,
                filter=expression,
                output_fields=[
                    "chunk_id",
                    "document_id",
                    "title",
                    "content",
                    "domain",
                    "source_name",
                    "source_url",
                    "metadata",
                ],
            )
        except Exception as exc:  # noqa: BLE001
            raise VectorStoreError(str(exc)) from exc
        return self._normalize_search_result(result)

    def _get_client(self):
        if self._client is None:
            try:
                from pymilvus import MilvusClient
            except ImportError as exc:
                raise MilvusClientUnavailable("pymilvus is not installed; install it before connecting to Milvus") from exc
            kwargs: dict[str, Any] = {
                "uri": self.config.effective_uri,
                "db_name": self.config.database,
                "timeout": self.config.timeout_seconds,
            }
            if self.config.token:
                kwargs["token"] = self.config.token
            self._client = MilvusClient(**kwargs)
        return self._client

    def _create_schema(self, client: Any, spec: CollectionSpec) -> Any:
        schema = client.create_schema(auto_id=False, enable_dynamic_field=True)
        for field in spec.fields:
            data_type = self._milvus_data_type(field.data_type)
            kwargs: dict[str, Any] = {
                "field_name": field.name,
                "datatype": data_type,
                "is_primary": field.is_primary,
                "auto_id": field.auto_id,
                "nullable": field.nullable,
            }
            if field.max_length:
                kwargs["max_length"] = field.max_length
            if field.data_type == "float_vector":
                kwargs["dim"] = spec.vector_dim
            schema.add_field(**kwargs)
        return schema

    def _create_index_params(self, client: Any, spec: CollectionSpec) -> Any:
        index_params = client.prepare_index_params()
        index_params.add_index(
            field_name=spec.vector_field,
            index_type=spec.index_type,
            metric_type=spec.metric_type,
            params={"M": 16, "efConstruction": 200} if spec.index_type == "HNSW" else {},
        )
        return index_params

    def _milvus_data_type(self, data_type: str):
        from pymilvus import DataType

        mapping = {
            "varchar": DataType.VARCHAR,
            "int64": DataType.INT64,
            "float": DataType.FLOAT,
            "float_vector": DataType.FLOAT_VECTOR,
        }
        try:
            return mapping[data_type]
        except KeyError as exc:
            raise VectorStoreError(f"Unsupported Milvus field type: {data_type}") from exc

    def _build_filter_expression(self, filters: dict[str, str] | None) -> str:
        if not filters:
            return ""
        expressions: list[str] = []
        for key, value in filters.items():
            safe_key = "".join(ch for ch in key if ch.isalnum() or ch == "_")
            safe_value = value.replace("\\", "\\\\").replace('"', '\\"')
            if safe_key and safe_value:
                expressions.append(f'{safe_key} == "{safe_value}"')
        return " and ".join(expressions)

    def _normalize_search_result(self, result: Any) -> list[dict]:
        if not result:
            return []
        hits = result[0] if isinstance(result, list) and result and isinstance(result[0], list) else result
        rows: list[dict] = []
        for hit in hits:
            if isinstance(hit, dict):
                entity = dict(hit.get("entity") or hit)
                score = hit.get("score", hit.get("distance", entity.get("score", 0.0)))
            else:
                entity = dict(getattr(hit, "entity", {}) or {})
                score = getattr(hit, "score", getattr(hit, "distance", 0.0))
            entity["score"] = float(score or 0.0)
            rows.append(entity)
        return rows
