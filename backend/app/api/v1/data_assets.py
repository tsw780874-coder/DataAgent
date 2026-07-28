from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.data_assets import DataAssetImportRequest, DataAssetService, get_default_data_asset_service
from pydantic import BaseModel, Field

router = APIRouter(prefix="/data-assets", tags=["data-assets"])


class DataAssetQueryRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=4096, description="SELECT-only SQL query")


@router.post("/import")
def import_data_assets(
    request: DataAssetImportRequest,
    current_user: UserRead = Depends(get_current_user),
    service: DataAssetService = Depends(get_default_data_asset_service),
) -> dict:
    _require_admin(current_user)
    return service.import_assets(request).to_dict()


@router.get("")
def list_data_assets(
    domain: str | None = Query(default=None),
    _: UserRead = Depends(get_current_user),
    service: DataAssetService = Depends(get_default_data_asset_service),
) -> list[dict]:
    return [asset.to_dict() for asset in service.list_assets(domain=domain)]


@router.get("/{dataset_id}")
def get_data_asset(
    dataset_id: str,
    _: UserRead = Depends(get_current_user),
    service: DataAssetService = Depends(get_default_data_asset_service),
) -> dict:
    return service.get_asset(dataset_id).to_dict()


@router.post("/{dataset_id}/query")
def query_data_asset(
    dataset_id: str,
    request: DataAssetQueryRequest,
    current_user: UserRead = Depends(get_current_user),
    service: DataAssetService = Depends(get_default_data_asset_service),
) -> dict:
    """Execute a read-only SQL query against a registered CSV DataAsset via DuckDB."""
    return service.execute_query(dataset_id, request.sql)


def _require_admin(current_user: UserRead) -> None:
    if current_user.role != "ADMIN":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only admins can import data assets")
