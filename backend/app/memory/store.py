from abc import ABC, abstractmethod
from collections import defaultdict
from typing import Any


class MemoryStore(ABC):
    @abstractmethod
    async def search(self, *, tenant_id: str, user_id: str, query: str) -> dict[str, Any]:
        """Return memory relevant to the current agent run."""

    @abstractmethod
    async def save(self, *, tenant_id: str, user_id: str, key: str, value: Any) -> None:
        """Persist a memory item for later runs."""


class InMemoryMemoryStore(MemoryStore):
    def __init__(self) -> None:
        self._items: dict[tuple[str, str], dict[str, Any]] = defaultdict(dict)

    async def search(self, *, tenant_id: str, user_id: str, query: str) -> dict[str, Any]:
        return dict(self._items[(tenant_id, user_id)])

    async def save(self, *, tenant_id: str, user_id: str, key: str, value: Any) -> None:
        self._items[(tenant_id, user_id)][key] = value
