from __future__ import annotations

from dataclasses import replace
from uuid import uuid4

from fastapi import HTTPException, status

from app.memory.schemas import CreateMemoryRequest, MemoryRecord, UpdateMemoryRequest
from app.memory.sqlite_store import SQLiteUserMemoryStore


class UserMemoryService:
    def __init__(self, *, store: SQLiteUserMemoryStore) -> None:
        self.store = store

    def list_memories(self, user_id: str) -> list[MemoryRecord]:
        return self.store.list_for_user(user_id)

    def create_memory(self, *, user_id: str, request: CreateMemoryRequest) -> MemoryRecord:
        return self.store.create(
            MemoryRecord(
                id=f"mem_{uuid4().hex}",
                user_id=user_id,
                key=request.key.strip(),
                value=request.value,
                category=request.category,
                source=request.source,
                confidence=request.confidence,
                enabled=request.enabled,
            )
        )

    def update_memory(self, *, user_id: str, memory_id: str, request: UpdateMemoryRequest) -> MemoryRecord:
        current = self._get_for_user(user_id=user_id, memory_id=memory_id)
        updated = replace(
            current,
            key=request.key.strip() if request.key else current.key,
            value=request.value if request.value is not None else current.value,
            category=request.category if request.category is not None else current.category,
            source=request.source if request.source is not None else current.source,
            confidence=request.confidence if request.confidence is not None else current.confidence,
            enabled=request.enabled if request.enabled is not None else current.enabled,
        )
        return self.store.update(updated)

    def delete_memory(self, *, user_id: str, memory_id: str) -> None:
        self._get_for_user(user_id=user_id, memory_id=memory_id)
        self.store.delete(memory_id)

    def _get_for_user(self, *, user_id: str, memory_id: str) -> MemoryRecord:
        memory = self.store.get(memory_id)
        if memory is None or memory.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory item not found")
        return memory
