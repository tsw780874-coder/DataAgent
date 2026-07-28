from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.core.config import Settings, get_settings
from app.online_search import (
    OnlineSearchConfigRead,
    OnlineSearchConfigUpdate,
    OnlineSearchLogRead,
    OnlineSearchService,
    OnlineSearchTestRequest,
    OnlineSearchTestResult,
    SQLiteOnlineSearchStore,
)

router = APIRouter(prefix="/online-search", tags=["online-search"])


def get_online_search_service(settings: Settings = Depends(get_settings)) -> OnlineSearchService:
    return OnlineSearchService(
        settings=settings,
        store=SQLiteOnlineSearchStore(settings.app_state_database_path),
    )


@router.get("/config", response_model=OnlineSearchConfigRead)
def get_online_search_config(
    current_user: UserRead = Depends(get_current_user),
    service: OnlineSearchService = Depends(get_online_search_service),
) -> OnlineSearchConfigRead:
    return service.read_config(current_user.id)


@router.put("/config", response_model=OnlineSearchConfigRead)
def save_online_search_config(
    request: OnlineSearchConfigUpdate,
    current_user: UserRead = Depends(get_current_user),
    service: OnlineSearchService = Depends(get_online_search_service),
) -> OnlineSearchConfigRead:
    return service.save_config(current_user.id, request)


@router.post("/test", response_model=OnlineSearchTestResult)
async def test_online_search_connection(
    request: OnlineSearchTestRequest,
    current_user: UserRead = Depends(get_current_user),
    service: OnlineSearchService = Depends(get_online_search_service),
) -> OnlineSearchTestResult:
    return await service.test_connection(current_user.id, request)


@router.get("/logs", response_model=list[OnlineSearchLogRead])
def list_online_search_logs(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: UserRead = Depends(get_current_user),
    service: OnlineSearchService = Depends(get_online_search_service),
) -> list[OnlineSearchLogRead]:
    return service.list_logs(current_user.id, is_admin=current_user.role == "ADMIN", limit=limit)
