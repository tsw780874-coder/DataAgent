from __future__ import annotations

from pathlib import Path

from app.external_providers.loader import ExternalProviderConfigLoader
from app.external_providers.schemas import ExternalProviderConfig


class ExternalProviderRegistry:
    def __init__(self, providers: list[ExternalProviderConfig]) -> None:
        self._providers = {provider.provider_id: provider for provider in providers}

    @classmethod
    def from_directory(cls, config_dir: Path) -> "ExternalProviderRegistry":
        return cls(ExternalProviderConfigLoader(config_dir).load_all())

    def get(self, provider_id: str) -> ExternalProviderConfig:
        try:
            return self._providers[provider_id]
        except KeyError as exc:
            raise KeyError(f"External provider is not registered: {provider_id}") from exc

    def list(self, *, domain: str | None = None, source_type: str | None = None, enabled_only: bool = True) -> list[ExternalProviderConfig]:
        providers = list(self._providers.values())
        if enabled_only:
            providers = [provider for provider in providers if provider.enabled]
        if domain:
            providers = [provider for provider in providers if provider.domain == domain]
        if source_type:
            providers = [provider for provider in providers if provider.source_type == source_type]
        return sorted(providers, key=lambda provider: provider.provider_id)
