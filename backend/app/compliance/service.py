from __future__ import annotations

from fastapi import HTTPException, status

from app.compliance.schemas import ComplianceDocumentRecord, UserAgreementRecord
from app.compliance.store import SQLiteComplianceStore, agreement_id


class ComplianceService:
    def __init__(self, *, store: SQLiteComplianceStore) -> None:
        self.store = store

    def list_documents(self) -> list[ComplianceDocumentRecord]:
        return self.store.list_documents()

    def list_agreements(self, user_id: str) -> list[UserAgreementRecord]:
        return self.store.list_agreements(user_id)

    def accept_document(self, *, user_id: str, document_id: str) -> UserAgreementRecord:
        document = self.store.get_document(document_id)
        if document is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Compliance document not found")
        return self.store.accept(
            UserAgreementRecord(
                id=agreement_id(user_id=user_id, document_id=document.id, version=document.version),
                user_id=user_id,
                document_id=document.id,
                code=document.code,
                version=document.version,
            )
        )
