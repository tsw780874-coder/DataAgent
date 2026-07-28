"""Tamper-evident audit log with hash chaining."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class AuditEntry:
    event_id: str
    user_id: str
    action: str
    resource: str
    details: dict = field(default_factory=dict)
    timestamp: str = field(default_factory=_utc_now_iso)
    previous_hash: str = ""


class AuditLogChain:
    """Append-only audit log where each entry's hash links to the previous."""

    def __init__(self) -> None:
        self._entries: list[AuditEntry] = []

    def append(self, user_id: str, action: str, resource: str, **details) -> AuditEntry:
        prev_hash = self._chain_hash() if self._entries else "genesis"
        entry = AuditEntry(
            event_id=_hash_string(f"{user_id}:{action}:{resource}:{_utc_now_iso()}")[:16],
            user_id=user_id,
            action=action,
            resource=resource,
            details=details,
            previous_hash=prev_hash,
        )
        self._entries.append(entry)
        return entry

    def verify(self) -> bool:
        """Verify the hash chain is intact."""
        prev = "genesis"
        for entry in self._entries:
            if entry.previous_hash != prev:
                return False
            prev = self._entry_hash(entry)
        return True

    def export(self) -> list[dict]:
        return [
            {
                "event_id": e.event_id,
                "user_id": e.user_id,
                "action": e.action,
                "resource": e.resource,
                "details": e.details,
                "timestamp": e.timestamp,
                "previous_hash": e.previous_hash,
                "entry_hash": self._entry_hash(e),
            }
            for e in self._entries
        ]

    def _chain_hash(self) -> str:
        return self._entry_hash(self._entries[-1]) if self._entries else "genesis"

    @staticmethod
    def _entry_hash(entry: AuditEntry) -> str:
        payload = json.dumps(
            {
                "event_id": entry.event_id,
                "user_id": entry.user_id,
                "action": entry.action,
                "resource": entry.resource,
                "timestamp": entry.timestamp,
                "previous_hash": entry.previous_hash,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return _hash_string(payload)


def _hash_string(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
