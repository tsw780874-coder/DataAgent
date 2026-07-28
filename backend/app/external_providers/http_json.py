from __future__ import annotations

import os
import re
from typing import Any

import httpx

from app.external_providers.schemas import ExternalProviderConfig, ExternalProviderFetchResult


class ExternalProviderError(RuntimeError):
    pass


class ConfigurableHttpJsonProvider:
    def __init__(self, config: ExternalProviderConfig, *, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self.config = config
        self.transport = transport

    async def fetch(self, *, query: str, limit: int = 10, parameters: dict[str, Any] | None = None) -> ExternalProviderFetchResult:
        parameters = parameters or {}
        context = {"query": query, "limit": limit, "parameters": parameters}
        url = _render_template(self.config.request.url, context)
        query_params = self._request_params(context)
        headers = self._request_headers(context)
        body = self._request_body(context)

        try:
            async with httpx.AsyncClient(
                timeout=self.config.request.timeout_seconds or 10,
                transport=self.transport,
            ) as client:
                response = await client.request(
                    self.config.request.method,
                    url,
                    params=query_params,
                    headers=headers,
                    json=body if body else None,
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ExternalProviderError(str(exc)) from exc

        payload = response.json()
        rows = self._map_rows(payload)
        if limit > 0:
            rows = rows[:limit]
        return ExternalProviderFetchResult(provider_id=self.config.provider_id, rows=rows, raw=payload)

    def _request_params(self, context: dict[str, Any]) -> dict[str, Any]:
        params = {key: _resolve_value(value, context) for key, value in self.config.request.query_params.items()}
        if self.config.auth.type == "query":
            params.update({key: _resolve_value(value, context) for key, value in self.config.auth.params.items()})
        return {key: value for key, value in params.items() if value is not None and value != ""}

    def _request_headers(self, context: dict[str, Any]) -> dict[str, str]:
        headers = {key: str(_resolve_value(value, context)) for key, value in self.config.request.headers.items()}
        if self.config.auth.type == "header":
            headers.update({key: str(_resolve_value(value, context)) for key, value in self.config.auth.headers.items()})
        return {key: value for key, value in headers.items() if value}

    def _request_body(self, context: dict[str, Any]) -> dict[str, Any]:
        return {key: _resolve_value(value, context) for key, value in self.config.request.body.items()}

    def _map_rows(self, payload: Any) -> list[dict[str, Any]]:
        items = _lookup_path(payload, self.config.response.items_path)
        if isinstance(items, dict):
            items = [items]
        if not isinstance(items, list):
            items = []

        rows: list[dict[str, Any]] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            row = {
                field_name: _extract_field(item, expression)
                for field_name, expression in self.config.response.fields.items()
            }
            row["provider"] = self.config.provider_id
            rows.append(row)
        return rows


def _resolve_value(value: Any, context: dict[str, Any]) -> Any:
    if isinstance(value, dict) and "env" in value:
        return os.getenv(str(value["env"]), "")
    if isinstance(value, str):
        return _render_template(value, context)
    if isinstance(value, dict):
        return {key: _resolve_value(nested, context) for key, nested in value.items()}
    if isinstance(value, list):
        return [_resolve_value(item, context) for item in value]
    return value


def _render_template(value: str, context: dict[str, Any]) -> str:
    def replace(match: re.Match[str]) -> str:
        path = match.group(1).strip()
        resolved = _lookup_path(context, path)
        return "" if resolved is None else str(resolved)

    return re.sub(r"\{\{\s*([^}]+)\s*\}\}", replace, value)


def _extract_field(item: dict[str, Any], expression: Any) -> Any:
    if not isinstance(expression, str):
        return expression
    if len(expression) >= 2 and expression[0] == "'" and expression[-1] == "'":
        return expression[1:-1]
    return _lookup_path(item, expression)


def _lookup_path(payload: Any, path: str) -> Any:
    if not path:
        return payload
    current = payload
    for part in path.split("."):
        if isinstance(current, dict):
            current = current.get(part)
            continue
        if isinstance(current, list) and part.isdigit():
            current = current[int(part)]
            continue
        return None
    return current
