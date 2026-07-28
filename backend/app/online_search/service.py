from __future__ import annotations

from typing import Any

import httpx

from app.core.config import Settings
from app.data.connectors import DataRetrievalRequest, DataSourceCandidate
from app.data.connectors.web_search import WebSearchConnector
from app.online_search.schemas import (
    PROVIDER_NAMES,
    OnlineSearchConfigRead,
    OnlineSearchConfigUpdate,
    OnlineSearchLogRead,
    OnlineSearchTestRequest,
    OnlineSearchTestResult,
)
from app.online_search.store import SQLiteOnlineSearchStore


class OnlineSearchService:
    def __init__(self, *, settings: Settings, store: SQLiteOnlineSearchStore) -> None:
        self.settings = settings
        self.store = store

    def read_config(self, user_id: str) -> OnlineSearchConfigRead:
        config = self._runtime_config_from_store(user_id)
        return self._read_model(config)

    def save_config(self, user_id: str, request: OnlineSearchConfigUpdate) -> OnlineSearchConfigRead:
        existing = self.store.get_config(user_id) or {}
        config = dict(existing)
        config.update(
            {
                "timeout_seconds": request.timeout_seconds or existing.get("timeout_seconds") or self.settings.online_search_timeout_seconds,
            }
        )
        for key in _key_fields():
            value = getattr(request, key)
            if value:
                config[_runtime_key_name(key)] = value
        saved = self.store.save_config(
            user_id,
            enabled=request.enabled,
            provider=request.provider or "auto",
            config=_strip_store_metadata(config),
        )
        return self._read_model(saved)

    async def test_connection(self, user_id: str, request: OnlineSearchTestRequest) -> OnlineSearchTestResult:
        config = self._runtime_config_from_store(user_id)
        if request.provider:
            config["provider"] = request.provider
        if request.api_key:
            config["api_key"] = request.api_key
        if request.mock_response:
            if not self.settings.allow_mock_transport:
                return OnlineSearchTestResult(
                    ok=False, provider=request.provider or "auto",
                    message="Mock transport is disabled in this environment", result_count=0
                )
            config["_http_transport"] = _mock_transport(request.mock_response)

        provider = str(config.get("provider") or "auto")
        try:
            result = await WebSearchConnector(
                DataSourceCandidate(
                    source_id="online_search_test",
                    name="Online Search Test",
                    source_type="web_search",
                    connector_type="web_search",
                    config=config,
                )
            ).retrieve(DataRetrievalRequest(query=request.query, limit=5))
            if result.row_count == 0:
                message = "在线搜索连接可达，但未返回结果；请更换 Provider 或测试关键词"
                self.store.add_log(
                    user_id=user_id,
                    provider=provider,
                    query=request.query,
                    ok=False,
                    result_count=0,
                    error=message,
                )
                return OnlineSearchTestResult(ok=False, provider=provider, message=message, result_count=0)
            self.store.add_log(
                user_id=user_id,
                provider=provider,
                query=request.query,
                ok=True,
                result_count=result.row_count,
            )
            return OnlineSearchTestResult(ok=True, provider=provider, message="在线搜索连接测试成功", result_count=result.row_count)
        except Exception as exc:
            self.store.add_log(
                user_id=user_id,
                provider=provider,
                query=request.query,
                ok=False,
                result_count=0,
                error=str(exc),
            )
            return OnlineSearchTestResult(ok=False, provider=provider, message=str(exc), result_count=0)

    def list_logs(self, user_id: str, *, is_admin: bool, limit: int = 50) -> list[OnlineSearchLogRead]:
        return [
            OnlineSearchLogRead(**record)
            for record in self.store.list_logs_for_user(user_id, include_all=is_admin, limit=limit)
        ]

    def runtime_config(self, user_id: str, request_config: dict[str, Any] | None = None) -> dict[str, Any]:
        config = self._runtime_config_from_store(user_id)
        config.update(request_config or {})
        return config

    def log_call(self, *, user_id: str, provider: str, query: str, ok: bool, result_count: int = 0, error: str = "") -> None:
        self.store.add_log(user_id=user_id, provider=provider, query=query, ok=ok, result_count=result_count, error=error)

    def _runtime_config_from_store(self, user_id: str) -> dict[str, Any]:
        config = _settings_config(self.settings)
        saved = self.store.get_config(user_id)
        if saved:
            config.update(_strip_store_metadata(saved))
            config["provider"] = saved.get("provider") or config["provider"]
            config["enabled"] = bool(saved.get("enabled")) or any(_configured_providers(config).values())
            config["updated_at"] = saved.get("updated_at")
        return config

    def _read_model(self, config: dict[str, Any]) -> OnlineSearchConfigRead:
        return OnlineSearchConfigRead(
            enabled=bool(config.get("enabled")),
            provider=str(config.get("provider") or "auto"),
            configured_providers=_configured_providers(config),
            timeout_seconds=float(config.get("timeout_seconds") or self.settings.online_search_timeout_seconds),
            updated_at=config.get("updated_at"),
        )


def _settings_config(settings: Settings) -> dict[str, Any]:
    config = {
        "provider": settings.online_search_provider or "auto",
        "tavily_api_key": settings.tavily_api_key,
        "brave_api_key": settings.brave_search_api_key,
        "baidu_qianfan_api_key": settings.baidu_qianfan_search_api_key,
        "tianapi_hot_rank_api_key": settings.tianapi_hot_rank_api_key,
        "alapi_hot_rank_api_key": settings.alapi_hot_rank_api_key,
        "timeout_seconds": settings.online_search_timeout_seconds,
    }
    config["enabled"] = any(_configured_providers(config).values())
    return config


def _configured_providers(config: dict[str, Any]) -> dict[str, bool]:
    return {
        "tavily": bool(config.get("tavily_api_key")),
        "brave": bool(config.get("brave_api_key")),
        "baidu_qianfan": bool(config.get("baidu_qianfan_api_key")),
        "tianapi_hot_rank": bool(config.get("tianapi_hot_rank_api_key")),
        "alapi_hot_rank": bool(config.get("alapi_hot_rank_api_key")),
    }


def _key_fields() -> tuple[str, ...]:
    return (
        "tavily_api_key",
        "brave_search_api_key",
        "baidu_qianfan_search_api_key",
        "tianapi_hot_rank_api_key",
        "alapi_hot_rank_api_key",
    )


def _runtime_key_name(field_name: str) -> str:
    return "brave_api_key" if field_name == "brave_search_api_key" else field_name.replace("_search_api_key", "_api_key")


def _strip_store_metadata(config: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in config.items()
        if key not in {"enabled", "provider", "updated_at"} and key in {*PROVIDER_NAMES, *(_configured_providers(config).keys()), "timeout_seconds", "api_key", "brave_api_key", "tavily_api_key", "baidu_qianfan_api_key", "tianapi_hot_rank_api_key", "alapi_hot_rank_api_key"}
    }


def _mock_transport(mock_response: dict[str, Any]) -> httpx.MockTransport:
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=mock_response)

    return httpx.MockTransport(handler)
