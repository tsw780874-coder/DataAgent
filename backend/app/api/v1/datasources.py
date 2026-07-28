from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.data_analysis.schema import DataSourceSchema
from app.datasources.schemas import (
    CreateDataSourceRequest,
    DataSourceRead,
    DataSourceSampleRead,
    DataSourceTestResult,
)
from app.datasources.service import DataSourceService
from app.api.dependencies import get_datasource_service

router = APIRouter(prefix="/datasources", tags=["datasources"])


@router.post("", response_model=DataSourceRead, status_code=status.HTTP_201_CREATED)
def create_datasource(
    request: CreateDataSourceRequest,
    current_user: UserRead = Depends(get_current_user),
    service: DataSourceService = Depends(get_datasource_service),
) -> DataSourceRead:
    record = service.create(owner_user_id=current_user.id, request=request)
    return record.to_read_model()


@router.get("", response_model=list[DataSourceRead])
def list_datasources(
    current_user: UserRead = Depends(get_current_user),
    service: DataSourceService = Depends(get_datasource_service),
) -> list[DataSourceRead]:
    records = service.list_for_user(user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    return [record.to_read_model() for record in records]


@router.get("/{datasource_id}", response_model=DataSourceRead)
def get_datasource(
    datasource_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: DataSourceService = Depends(get_datasource_service),
) -> DataSourceRead:
    record = service.get(datasource_id=datasource_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")
    return record.to_read_model()


@router.post("/{datasource_id}/test", response_model=DataSourceTestResult)
async def test_datasource(
    datasource_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: DataSourceService = Depends(get_datasource_service),
) -> DataSourceTestResult:
    return await service.test_connection(datasource_id=datasource_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")


@router.get("/{datasource_id}/schema", response_model=DataSourceSchema)
async def inspect_datasource_schema(
    datasource_id: str,
    current_user: UserRead = Depends(get_current_user),
    service: DataSourceService = Depends(get_datasource_service),
) -> DataSourceSchema:
    return await service.inspect_schema(datasource_id=datasource_id, user_id=current_user.id, is_admin=current_user.role == "ADMIN")


@router.get("/{datasource_id}/sample", response_model=DataSourceSampleRead)
async def sample_datasource_table(
    datasource_id: str,
    table: str = Query(min_length=1, max_length=128),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: UserRead = Depends(get_current_user),
    service: DataSourceService = Depends(get_datasource_service),
) -> DataSourceSampleRead:
    return await service.sample_table(
        datasource_id=datasource_id,
        table_name=table,
        limit=limit,
        user_id=current_user.id,
        is_admin=current_user.role == "ADMIN",
    )
