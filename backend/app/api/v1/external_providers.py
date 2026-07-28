from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Query

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.core.config import Settings, get_settings
from app.external_providers import ExternalProviderRegistry

router = APIRouter(prefix="/external-providers", tags=["external-providers"])


def get_external_provider_registry(settings: Settings = Depends(get_settings)) -> ExternalProviderRegistry:
    return ExternalProviderRegistry.from_directory(Path(settings.external_provider_config_dir))


@router.get("")
def list_external_providers(
    domain: str | None = Query(default=None),
    source_type: str | None = Query(default=None),
    current_user: UserRead = Depends(get_current_user),
    registry: ExternalProviderRegistry = Depends(get_external_provider_registry),
) -> list[dict[str, Any]]:
    _ = current_user
    return [
        provider.safe_dict()
        for provider in registry.list(domain=domain, source_type=source_type)
    ]
