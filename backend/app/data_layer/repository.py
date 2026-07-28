"""Generic Repository pattern for pluggable storage backends.

All existing SQLite stores remain untouched. New PostgreSQL implementations
extend Repository[T] alongside the SQLite originals.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

T = TypeVar("T")


class Repository(ABC, Generic[T]):
    """Abstract repository for domain entity persistence."""

    @abstractmethod
    async def find_by_id(self, entity_id: str) -> T | None:
        """Return a single entity by primary key."""

    @abstractmethod
    async def find_all(self, *, limit: int = 100, offset: int = 0) -> list[T]:
        """Return a page of entities."""

    @abstractmethod
    async def save(self, entity: T) -> T:
        """Insert or update an entity."""

    @abstractmethod
    async def delete(self, entity_id: str) -> bool:
        """Remove an entity. Returns True if it existed."""
