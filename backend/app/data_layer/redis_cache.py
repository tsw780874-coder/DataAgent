import json
from typing import Any


class RedisCache:
    """Redis interface for agent state, SSE stream messages, sessions, and hot-query cache."""

    def __init__(self, *, client: Any | None = None, redis_url: str | None = None, namespace: str = "dataagent") -> None:
        self._client = client
        self._redis_url = redis_url
        self._namespace = namespace

    async def set_agent_state(self, run_id: str, value: dict[str, Any], *, ttl_seconds: int = 300) -> None:
        await self._set_json(f"agent_state:{run_id}", value, ttl_seconds)

    async def get_agent_state(self, run_id: str) -> dict[str, Any] | None:
        return await self._get_json(f"agent_state:{run_id}")

    async def publish_sse_message(self, run_id: str, value: dict[str, Any], *, ttl_seconds: int = 60) -> None:
        await self._set_json(f"sse:{run_id}", value, ttl_seconds)

    async def get_sse_message(self, run_id: str) -> dict[str, Any] | None:
        return await self._get_json(f"sse:{run_id}")

    async def set_session_memory(self, session_id: str, value: dict[str, Any], *, ttl_seconds: int = 1800) -> None:
        await self._set_json(f"session:{session_id}", value, ttl_seconds)

    async def get_session_memory(self, session_id: str) -> dict[str, Any] | None:
        return await self._get_json(f"session:{session_id}")

    async def set_hot_query(self, cache_key: str, value: dict[str, Any], *, ttl_seconds: int = 120) -> None:
        await self._set_json(f"hot_query:{cache_key}", value, ttl_seconds)

    async def get_hot_query(self, cache_key: str) -> dict[str, Any] | None:
        return await self._get_json(f"hot_query:{cache_key}")

    async def delete(self, key: str) -> int:
        return await self._client_instance().delete(self._key(key))

    async def _set_json(self, key: str, value: dict[str, Any], ttl_seconds: int) -> None:
        await self._client_instance().set(self._key(key), json.dumps(value, ensure_ascii=False), ex=ttl_seconds)

    async def _get_json(self, key: str) -> dict[str, Any] | None:
        value = await self._client_instance().get(self._key(key))
        if value is None:
            return None
        if isinstance(value, bytes):
            value = value.decode("utf-8")
        return json.loads(value)

    def _key(self, key: str) -> str:
        return f"{self._namespace}:{key}"

    def _client_instance(self) -> Any:
        if self._client is not None:
            return self._client
        if not self._redis_url:
            raise RuntimeError("Redis client or redis_url must be configured")
        try:
            from redis import asyncio as redis_asyncio
        except ImportError as exc:
            raise RuntimeError("redis is required for Redis cache connections") from exc
        self._client = redis_asyncio.from_url(self._redis_url, decode_responses=True)
        return self._client
