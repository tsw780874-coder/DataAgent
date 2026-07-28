from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.router import DomainIntent


@dataclass(frozen=True)
class RequiredDataSource:
    source_type: str
    purpose: str
    freshness_days: int | None = None
    required: bool = True


@dataclass(frozen=True)
class DataRequirementPlan:
    question: str
    domain_intent: DomainIntent
    intent: str
    required_sources: list[RequiredDataSource] = field(default_factory=list)
    analysis_skills: list[str] = field(default_factory=list)
    requires_citations: bool = False
    missing_source_policy: str = "prompt_user_to_connect_datasource"
    notes: list[str] = field(default_factory=list)
