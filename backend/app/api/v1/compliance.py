from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, status

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.compliance import ComplianceService, SQLiteComplianceStore
from app.core.config import Settings, get_settings

router = APIRouter(prefix="/compliance", tags=["compliance"])


def get_compliance_service(settings: Settings = Depends(get_settings)) -> ComplianceService:
    return ComplianceService(store=SQLiteComplianceStore(settings.app_state_database_path))


@router.get("/documents")
def list_compliance_documents(
    _: UserRead = Depends(get_current_user),
    service: ComplianceService = Depends(get_compliance_service),
) -> list[dict]:
    return [asdict(document) for document in service.list_documents()]


@router.get("/my-agreements")
def list_my_agreements(
    current_user: UserRead = Depends(get_current_user),
    service: ComplianceService = Depends(get_compliance_service),
) -> list[dict]:
    return [asdict(agreement) for agreement in service.list_agreements(current_user.id)]


@router.post("/documents/{document_id}/accept", status_code=status.HTTP_201_CREATED)
def accept_compliance_document(
    document_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: ComplianceService = Depends(get_compliance_service),
) -> dict:
    return asdict(service.accept_document(user_id=current_user.id, document_id=document_id))
