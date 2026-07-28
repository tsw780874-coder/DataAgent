from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, Response, status

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.chat_sessions import (
    ChatSessionService,
    CreateChatMessageRequest,
    CreateChatSessionRequest,
    SQLiteChatSessionStore,
    UpdateChatSessionRequest,
)
from app.core.config import Settings, get_settings

router = APIRouter(prefix="/chat", tags=["chat"])


def get_chat_service(settings: Settings = Depends(get_settings)) -> ChatSessionService:
    return ChatSessionService(store=SQLiteChatSessionStore(settings.app_state_database_path))


@router.get("/sessions")
def list_chat_sessions(
    current_user: UserRead = Depends(get_current_user),
    service: ChatSessionService = Depends(get_chat_service),
) -> list[dict]:
    return [asdict(session) for session in service.list_sessions(user_id=current_user.id, is_admin=current_user.role == "ADMIN")]


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
def create_chat_session(
    request: CreateChatSessionRequest,
    current_user: UserRead = Depends(get_current_user),
    service: ChatSessionService = Depends(get_chat_service),
) -> dict:
    return asdict(service.create_session(user_id=current_user.id, request=request))


@router.patch("/sessions/{session_id}")
def update_chat_session(
    session_id: str,
    request: UpdateChatSessionRequest,
    current_user: UserRead = Depends(get_current_user),
    service: ChatSessionService = Depends(get_chat_service),
) -> dict:
    return asdict(service.update_session(session_id=session_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN", request=request))


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def archive_chat_session(
    session_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: ChatSessionService = Depends(get_chat_service),
) -> Response:
    service.archive_session(session_id=session_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/sessions/{session_id}/messages")
def list_chat_messages(
    session_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: ChatSessionService = Depends(get_chat_service),
) -> list[dict]:
    return [asdict(message) for message in service.list_messages(session_id=session_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")]


@router.post("/sessions/{session_id}/messages", status_code=status.HTTP_201_CREATED)
def add_chat_message(
    session_id: str,
    request: CreateChatMessageRequest,
    current_user: UserRead = Depends(get_current_user),
    service: ChatSessionService = Depends(get_chat_service),
) -> dict:
    return asdict(service.add_message(session_id=session_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN", request=request))
