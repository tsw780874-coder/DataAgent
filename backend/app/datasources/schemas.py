from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class DataSourceType(StrEnum):
    SQLITE = "sqlite"
    POSTGRESQL = "postgresql"
    DUCKDB = "duckdb"


class CreateDataSourceRequest(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    type: DataSourceType
    config: dict[str, Any] = Field(default_factory=dict)


class DataSourceRead(BaseModel):
    id: str
    name: str
    type: DataSourceType
    owner_user_id: str
    config_summary: dict[str, Any]
    created_at: str
    updated_at: str


class DataSourceTestResult(BaseModel):
    ok: bool
    message: str
    table_count: int = 0


class DataSourceSampleRead(BaseModel):
    sql: str
    rows: list[dict[str, Any]]
    row_count: int


@dataclass(frozen=True)
class DataSourceRecord:
    id: str
    name: str
    type: DataSourceType
    owner_user_id: str
    config: dict[str, Any]
    created_at: str = field(default_factory=utc_now_iso)
    updated_at: str = field(default_factory=utc_now_iso)

    def to_read_model(self) -> DataSourceRead:
        return DataSourceRead(
            id=self.id,
            name=self.name,
            type=self.type,
            owner_user_id=self.owner_user_id,
            config_summary=summarize_config(self.type, self.config),
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["type"] = self.type.value
        return payload


def summarize_config(datasource_type: DataSourceType, config: dict[str, Any]) -> dict[str, Any]:
    if datasource_type in {DataSourceType.SQLITE, DataSourceType.DUCKDB}:
        path = str(config.get("database_path") or config.get("path") or "")
        return {"database_path": path}
    if datasource_type == DataSourceType.POSTGRESQL:
        return {
            "host": config.get("host", ""),
            "port": config.get("port", 5432),
            "database": config.get("database", ""),
            "user": config.get("user", ""),
            "sslmode": config.get("sslmode"),
        }
    return {}
