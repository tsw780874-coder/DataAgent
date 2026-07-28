from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, Response, status

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.core.config import Settings, get_settings
from app.memory import CreateMemoryRequest, SQLiteUserMemoryStore, UpdateMemoryRequest, UserMemoryService

router = APIRouter(prefix="/memory", tags=["memory"])


def get_memory_service(settings: Settings = Depends(get_settings)) -> UserMemoryService:
    return UserMemoryService(store=SQLiteUserMemoryStore(settings.app_state_database_path))


@router.get("")
def list_memory(
    current_user: UserRead = Depends(get_current_user),
    service: UserMemoryService = Depends(get_memory_service),
) -> list[dict]:
    return [asdict(memory) for memory in service.list_memories(current_user.id)]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_memory(
    request: CreateMemoryRequest,
    current_user: UserRead = Depends(get_current_user),
    service: UserMemoryService = Depends(get_memory_service),
) -> dict:
    return asdict(service.create_memory(user_id=current_user.id, request=request))


@router.patch("/{memory_id}")
def update_memory(
    memory_id: str,
    request: UpdateMemoryRequest,
    current_user: UserRead = Depends(get_current_user),
    service: UserMemoryService = Depends(get_memory_service),
) -> dict:
    return asdict(service.update_memory(user_id=current_user.id, memory_id=memory_id, request=request))


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    memory_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: UserMemoryService = Depends(get_memory_service),
) -> Response:
    service.delete_memory(user_id=current_user.id, memory_id=memory_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
