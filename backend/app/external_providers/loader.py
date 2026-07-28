from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from app.external_providers.schemas import (
    ExternalProviderAuth,
    ExternalProviderConfig,
    ExternalProviderRequest,
    ExternalProviderResponseMapping,
)


class ExternalProviderConfigLoader:
    def __init__(self, config_dir: Path) -> None:
        self.config_dir = config_dir

    def load_all(self) -> list[ExternalProviderConfig]:
        if not self.config_dir.exists():
            return []
        return [self.load_file(path) for path in sorted(self.config_dir.glob("*.yaml"))]

    def load_file(self, path: Path) -> ExternalProviderConfig:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        return self.from_dict(raw)

    @staticmethod
    def from_dict(raw: dict[str, Any]) -> ExternalProviderConfig:
        auth = raw.get("auth") or {}
        request = raw.get("request") or {}
        response = raw.get("response") or {}
        return ExternalProviderConfig(
            provider_id=str(raw["provider_id"]),
            display_name=str(raw.get("display_name") or raw["provider_id"]),
            domain=str(raw.get("domain") or "general"),
            source_type=str(raw.get("source_type") or "api"),
            description=str(raw.get("description") or ""),
            enabled=bool(raw.get("enabled", True)),
            auth=ExternalProviderAuth(
                type=str(auth.get("type") or "none"),
                headers=dict(auth.get("headers") or {}),
                params=dict(auth.get("params") or {}),
            ),
            request=ExternalProviderRequest(
                method=str(request.get("method") or "GET").upper(),
                url=str(request.get("url") or ""),
                query_params=dict(request.get("query_params") or {}),
                headers=dict(request.get("headers") or {}),
                body=dict(request.get("body") or {}),
                timeout_seconds=request.get("timeout_seconds"),
            ),
            response=ExternalProviderResponseMapping(
                items_path=str(response.get("items_path") or ""),
                fields=dict(response.get("fields") or {}),
            ),
        )
