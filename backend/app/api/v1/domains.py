from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.domain import DomainKnowledgeRegistry

router = APIRouter(prefix="/domains", tags=["domains"])


@router.get("")
def list_domains(_: UserRead = Depends(get_current_user)) -> list[dict[str, Any]]:
    registry = DomainKnowledgeRegistry.from_default_configs()
    payload: list[dict[str, Any]] = []
    for domain in registry.list_domains():
        payload.append(
            {
                "name": domain.domain_name,
                "display_name": domain.display_name,
                "description": domain.description,
                "status": domain.status,
                "keywords": domain.keywords,
                "metrics": [asdict(metric) for metric in domain.metrics],
                "data_sources": domain.data_sources,
                "analysis_types": domain.analysis_types,
                "business_rules": domain.business_rules,
                "workflow_name": domain.workflow_name,
                "analysis_template": asdict(domain.analysis_template),
            }
        )
    return payload
