from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

import pandas as pd

from app.data.connectors import DataRetrievalResult


class RetrievalLevel(StrEnum):
    ENTERPRISE = "enterprise"
    DOMAIN = "domain"
    WEB_SEARCH = "web_search"
    RAG = "rag"
    FALLBACK = "fallback"


@dataclass(frozen=True)
class RequiredDataSource:
    level: RetrievalLevel
    source_type: str
    purpose: str
    freshness_days: int | None = None
    required: bool = False


@dataclass(frozen=True)
class DataAcquisitionPlan:
    question: str
    domain: str
    intent: str
    analysis_skills: list[str]
    required_sources: list[RequiredDataSource]
    requires_citations: bool
    parallel: bool = True


@dataclass(frozen=True)
class IntelligenceSourceCandidate:
    source_id: str
    name: str
    level: RetrievalLevel
    source_type: str
    connector_type: str
    provider: str = ""
    config: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class IntelligenceEvent:
    event: str
    message: str
    level: RetrievalLevel | None = None
    source_id: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RetrievalFailure:
    source_id: str
    level: RetrievalLevel
    source_type: str
    error: str


@dataclass(frozen=True)
class RetrievedDataset:
    source_id: str
    level: RetrievalLevel
    source_type: str
    provider: str
    query: str
    frame: pd.DataFrame
    raw_result: DataRetrievalResult

    @classmethod
    def from_retrieval_result(
        cls,
        *,
        level: RetrievalLevel,
        source_type: str,
        provider: str,
        result: DataRetrievalResult,
    ) -> "RetrievedDataset":
        return cls(
            source_id=result.source_id,
            level=level,
            source_type=source_type,
            provider=provider,
            query=result.query,
            frame=result.frame,
            raw_result=result,
        )

    @property
    def row_count(self) -> int:
        return int(len(self.frame))


@dataclass(frozen=True)
class RetrievalRouterResult:
    status: str
    datasets: list[RetrievedDataset]
    failures: list[RetrievalFailure]
    events: list[IntelligenceEvent]


@dataclass(frozen=True)
class SourceCredibility:
    source_id: str
    score: float
    reason: str


@dataclass(frozen=True)
class SourceFreshness:
    source_id: str
    score: float
    reason: str


@dataclass(frozen=True)
class FusionConflict:
    source_a: str
    source_b: str
    field: str
    description: str


@dataclass(frozen=True)
class FusedDataset:
    frame: pd.DataFrame
    row_count: int
    sources: list[dict[str, Any]]
    citations: list[dict[str, Any]]
    confidence: float
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class FallbackResult:
    status: str
    message: str
    required_sources: list[dict[str, Any]]
    suggestions: list[str]
    fake_data_used: bool = False


@dataclass(frozen=True)
class DataIntelligenceResult:
    status: str
    plan: DataAcquisitionPlan
    events: list[IntelligenceEvent]
    retrieval: RetrievalRouterResult
    fused_data: FusedDataset | None
    fallback: FallbackResult | None = None
