from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ExternalProviderAuth:
    type: str = "none"
    headers: dict[str, Any] = field(default_factory=dict)
    params: dict[str, Any] = field(default_factory=dict)

    def safe_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"type": self.type}
        if self.headers:
            payload["headers"] = {key: _redact_secret_reference(value) for key, value in self.headers.items()}
        if self.params:
            payload["params"] = {key: _redact_secret_reference(value) for key, value in self.params.items()}
        return payload


@dataclass(frozen=True)
class ExternalProviderRequest:
    method: str
    url: str
    query_params: dict[str, Any] = field(default_factory=dict)
    headers: dict[str, Any] = field(default_factory=dict)
    body: dict[str, Any] = field(default_factory=dict)
    timeout_seconds: float | None = None


@dataclass(frozen=True)
class ExternalProviderResponseMapping:
    items_path: str = ""
    fields: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ExternalProviderConfig:
    provider_id: str
    display_name: str
    domain: str
    source_type: str
    description: str = ""
    enabled: bool = True
    auth: ExternalProviderAuth = field(default_factory=ExternalProviderAuth)
    request: ExternalProviderRequest = field(default_factory=lambda: ExternalProviderRequest(method="GET", url=""))
    response: ExternalProviderResponseMapping = field(default_factory=ExternalProviderResponseMapping)

    def safe_dict(self) -> dict[str, Any]:
        return {
            "provider_id": self.provider_id,
            "display_name": self.display_name,
            "domain": self.domain,
            "source_type": self.source_type,
            "description": self.description,
            "enabled": self.enabled,
            "auth": self.auth.safe_dict(),
            "request": {
                "method": self.request.method,
                "url": self.request.url,
                "query_params": {key: _redact_secret_reference(value) for key, value in self.request.query_params.items()},
                "headers": {key: _redact_secret_reference(value) for key, value in self.request.headers.items()},
                "body": {key: _redact_secret_reference(value) for key, value in self.request.body.items()},
                "timeout_seconds": self.request.timeout_seconds,
            },
            "response": {
                "items_path": self.response.items_path,
                "fields": self.response.fields,
            },
        }


@dataclass(frozen=True)
class ExternalProviderFetchResult:
    provider_id: str
    rows: list[dict[str, Any]]
    raw: Any


def _redact_secret_reference(value: Any) -> Any:
    if isinstance(value, dict) and "env" in value:
        return {"env": str(value["env"]), "configured": bool(_env_value(str(value["env"])))}
    if isinstance(value, dict):
        return {key: _redact_secret_reference(nested) for key, nested in value.items()}
    if isinstance(value, list):
        return [_redact_secret_reference(item) for item in value]
    return value


def _env_value(name: str) -> str:
    import os

    return os.getenv(name, "")
