from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


@dataclass(frozen=True)
class ComplianceDocumentRecord:
    id: str
    code: str
    title: str
    version: str
    content: str
    required: bool = True
    active: bool = True
    created_at: str = field(default_factory=utc_now_iso)


@dataclass(frozen=True)
class UserAgreementRecord:
    id: str
    user_id: str
    document_id: str
    code: str
    version: str
    accepted_at: str = field(default_factory=utc_now_iso)
