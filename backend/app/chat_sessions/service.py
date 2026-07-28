from __future__ import annotations

from uuid import uuid4

from fastapi import HTTPException, status

from app.chat_sessions.schemas import (
    ChatMessageRecord,
    ChatSessionRecord,
    CreateChatMessageRequest,
    CreateChatSessionRequest,
    UpdateChatSessionRequest,
)
from app.chat_sessions.store import SQLiteChatSessionStore


class ChatSessionService:
    def __init__(self, *, store: SQLiteChatSessionStore) -> None:
        self.store = store

    def create_session(self, *, user_id: str, request: CreateChatSessionRequest) -> ChatSessionRecord:
        return self.store.create_session(
            ChatSessionRecord(
                id=f"chat_{uuid4().hex}",
                user_id=user_id,
                title=request.title.strip(),
                mode=request.mode,
                datasource_id=request.datasource_id,
            )
        )

    def list_sessions(self, *, user_id: str, is_admin: bool) -> list[ChatSessionRecord]:
        return self.store.list_sessions(user_id, include_all=is_admin)

    def get_session_for_user(self, *, session_id: str, user_id: str, is_admin: bool) -> ChatSessionRecord:
        session = self.store.get_session(session_id)
        if session is None or (session.user_id != user_id and not is_admin):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
        return session

    def update_session(self, *, session_id: str, user_id: str, is_admin: bool, request: UpdateChatSessionRequest) -> ChatSessionRecord:
        self.get_session_for_user(session_id=session_id, user_id=user_id, is_admin=is_admin)
        updated = self.store.update_session(
            session_id=session_id,
            title=request.title.strip() if request.title else None,
            mode=request.mode,
            datasource_id=request.datasource_id,
        )
        if updated is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")
        return updated

    def archive_session(self, *, session_id: str, user_id: str, is_admin: bool) -> None:
        self.get_session_for_user(session_id=session_id, user_id=user_id, is_admin=is_admin)
        self.store.archive_session(session_id)

    def list_messages(self, *, session_id: str, user_id: str, is_admin: bool) -> list[ChatMessageRecord]:
        self.get_session_for_user(session_id=session_id, user_id=user_id, is_admin=is_admin)
        return self.store.list_messages(session_id)

    def add_message(self, *, session_id: str, user_id: str, is_admin: bool, request: CreateChatMessageRequest) -> ChatMessageRecord:
        session = self.get_session_for_user(session_id=session_id, user_id=user_id, is_admin=is_admin)
        return self.store.add_message(
            ChatMessageRecord(
                id=f"msg_{uuid4().hex}",
                session_id=session.id,
                user_id=user_id,
                role=request.role,
                content=request.content,
                model_used=request.model_used,
                metadata=request.metadata,
            )
        )
