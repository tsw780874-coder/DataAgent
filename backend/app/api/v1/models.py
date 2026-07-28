from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.core.config import Settings, get_settings
from app.models.catalog import build_model_catalog
from app.models.gateway import ModelRequest
from app.models.providers.deepseek import DeepSeekProvider
from app.models.providers.groq import GroqProvider
from app.models.providers.glm import GLMProvider
from app.models.providers.qwen import QwenProvider
from app.models.router import ModelRouter, ModelTaskType
from app.models.service import DefaultModelGateway, ModelGatewayError
from app.user_settings import ModelDefaultRequest, SQLiteUserPreferencesStore, UserSettingsService
from app.auth.repository import AuthRepository

router = APIRouter(prefix="/models", tags=["models"])


class ModelPingRequest(BaseModel):
    model: str = Field(min_length=1, max_length=128)
    prompt: str = Field(default="用中文回复：pong", min_length=1, max_length=200)
    timeout_seconds: float = Field(default=30, gt=0, le=60)


def get_user_settings_service(settings: Settings = Depends(get_settings)) -> UserSettingsService:
    return UserSettingsService(
        auth_repository=AuthRepository(settings.auth_database_path),
        preferences_store=SQLiteUserPreferencesStore(settings.app_state_database_path),
    )


@router.get("")
def list_models(
    _: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> list[dict[str, Any]]:
    return [asdict(item) for item in build_model_catalog(settings)]


@router.get("/routes")
def list_model_routes(
    current_user: UserRead = Depends(get_current_user),
    user_settings: UserSettingsService = Depends(get_user_settings_service),
) -> dict[str, dict[str, Any]]:
    router_policy = ModelRouter()
    default_model = user_settings.get_preferences(current_user.id).default_model
    return {
        task_type.value: {
            "primary_model": default_model or route.primary_model,
            "fallback_models": [candidate for candidate in route.candidates if candidate != default_model] if default_model else route.fallback_models,
            "candidates": [default_model, *[candidate for candidate in route.candidates if candidate != default_model]] if default_model else route.candidates,
            "manual_override": bool(default_model),
        }
        for task_type, route in router_policy.routes.items()
    }


@router.get("/default", response_model=ModelDefaultRequest)
def get_default_model(
    current_user: UserRead = Depends(get_current_user),
    user_settings: UserSettingsService = Depends(get_user_settings_service),
) -> ModelDefaultRequest:
    return user_settings.get_default_model(current_user.id)


@router.put("/default", response_model=ModelDefaultRequest)
def save_default_model(
    request: ModelDefaultRequest,
    current_user: UserRead = Depends(get_current_user),
    user_settings: UserSettingsService = Depends(get_user_settings_service),
) -> ModelDefaultRequest:
    return user_settings.save_default_model(current_user.id, request)


@router.get("/health")
def model_health(
    _: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    catalog = build_model_catalog(settings)
    missing = [item.id for item in catalog if not item.api_key_configured]
    configured = [item.id for item in catalog if item.api_key_configured]
    return {
        "status": "ok" if not missing else "degraded",
        "total_models": len(catalog),
        "configured_models": len(configured),
        "missing_models": missing,
        "configured_model_ids": configured,
    }


@router.post("/test")
async def test_model_connectivity(
    request: ModelPingRequest,
    current_user: UserRead = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can run live model tests")

    catalog_item = next((item for item in build_model_catalog(settings) if item.id == request.model), None)
    if catalog_item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Model not found")
    if not catalog_item.api_key_configured:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Model API key is not configured")

    gateway = DefaultModelGateway(
        providers=[
            DeepSeekProvider(api_key=settings.deepseek_api_key),
            QwenProvider(api_key=settings.qwen_api_key),
            GLMProvider(api_key=settings.glm_api_key, base_url=settings.glm_base_url),
            GroqProvider(api_key=settings.groq_api_key),
        ],
        max_retries=1,
        timeout_seconds=catalog_item.timeout_seconds,
    )
    try:
        response = await gateway.complete(
            ModelRequest(
                model=request.model,
                messages=[{"role": "user", "content": request.prompt}],
                task_type=_task_type_for_model(request.model),
                temperature=0,
                top_p=1,
                timeout_seconds=min(60, max(request.timeout_seconds, catalog_item.timeout_seconds)),
            )
        )
    except ModelGatewayError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc

    return {
        "ok": True,
        "model": response.model,
        "provider": response.usage.get("provider"),
        "content_preview": response.content[:120],
        "usage": response.usage,
    }


def _task_type_for_model(model: str) -> ModelTaskType:
    if model == "deepseek-v4-pro":
        return ModelTaskType.COMPLEX_REASONING
    if model == "deepseek-v4-flash":
        return ModelTaskType.NORMAL_ANALYSIS
    if model == "glm-4.7-flash":
        return ModelTaskType.SIMPLE
    return ModelTaskType.SIMPLE
