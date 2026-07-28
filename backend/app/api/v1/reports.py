from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import Response

from app.api.dependencies import get_report_service
from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.reports.schemas import ReportRead
from app.reports.service import ReportService

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=list[ReportRead])
def list_reports(
    current_user: UserRead = Depends(get_current_user),
    service: ReportService = Depends(get_report_service),
) -> list[ReportRead]:
    return service.list_reports(user_id=current_user.id, is_admin=current_user.role == "ADMIN")


@router.get("/{report_id}", response_model=ReportRead)
def get_report(
    report_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: ReportService = Depends(get_report_service),
) -> ReportRead:
    return service.get_report(report_id=report_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")


@router.get("/{report_id}/export")
def export_report(
    report_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: ReportService = Depends(get_report_service),
) -> Response:
    markdown = service.export_markdown(report_id=report_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    return Response(content=markdown, media_type="text/markdown; charset=utf-8")
