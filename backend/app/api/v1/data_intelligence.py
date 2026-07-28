from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.api.dependencies import get_datasource_service
from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.core.config import Settings, get_settings
from app.data_intelligence import DataIntelligenceService, DataSourceRegistry, RetrievalRouter
from app.datasources.service import DataSourceService
from app.external_providers import ExternalProviderRegistry
from app.universal_analysis import UniversalAnalysisOrchestrator

router = APIRouter(prefix="/data-intelligence", tags=["data-intelligence"])


class RunDataIntelligenceRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    allow_online_search: bool = False
    allow_rag: bool = True
    online_search_config: dict[str, Any] = Field(default_factory=dict)


@router.post("/run")
async def run_data_intelligence(
    request: RunDataIntelligenceRequest,
    current_user: UserRead = Depends(get_current_user),
    datasource_service: DataSourceService = Depends(get_datasource_service),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    result = await _run(request, current_user=current_user, datasource_service=datasource_service, settings=settings)
    return _to_plain(result)


@router.post("/run/stream")
async def stream_data_intelligence(
    request: RunDataIntelligenceRequest,
    current_user: UserRead = Depends(get_current_user),
    datasource_service: DataSourceService = Depends(get_datasource_service),
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    async def event_generator():
        result = await _run(request, current_user=current_user, datasource_service=datasource_service, settings=settings)
        for event in result.events:
            yield f"event: {event.event}\n"
            yield f"data: {json.dumps(_to_plain(event), ensure_ascii=False)}\n\n"
        yield "event: result\n"
        yield f"data: {json.dumps(_to_plain(result), ensure_ascii=False)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


async def _run(
    request: RunDataIntelligenceRequest,
    *,
    current_user: UserRead,
    datasource_service: DataSourceService,
    settings: Settings,
):
    domain_intent = UniversalAnalysisOrchestrator.with_default_components().domain_router.route(request.question)
    datasource_records = datasource_service.list_for_user(user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    service = DataIntelligenceService(
        registry=DataSourceRegistry(
            external_provider_registry=ExternalProviderRegistry.from_directory(Path(settings.external_provider_config_dir)),
        ),
        retrieval_router=RetrievalRouter(),
    )
    return await service.run(
        question=request.question,
        domain_intent=domain_intent,
        datasource_records=datasource_records,
        online_search_config=_online_search_config(settings, request.online_search_config) if request.allow_online_search else None,
    )


def _online_search_config(settings: Settings, request_config: dict[str, Any]) -> dict[str, Any]:
    config = {
        "provider": settings.online_search_provider or "auto",
        "tavily_api_key": settings.tavily_api_key,
        "brave_api_key": settings.brave_search_api_key,
        "baidu_qianfan_api_key": settings.baidu_qianfan_search_api_key,
        "tianapi_hot_rank_api_key": settings.tianapi_hot_rank_api_key,
        "alapi_hot_rank_api_key": settings.alapi_hot_rank_api_key,
        "timeout_seconds": settings.online_search_timeout_seconds,
    }
    config.update(request_config)
    return config


def _to_plain(value: Any) -> Any:
    if isinstance(value, pd.DataFrame):
        return value.head(50).to_dict(orient="records")
    if is_dataclass(value):
        return _to_plain(asdict(value))
    if isinstance(value, dict):
        return {key: _to_plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_plain(item) for item in value]
    if hasattr(value, "value"):
        return value.value
    return value
