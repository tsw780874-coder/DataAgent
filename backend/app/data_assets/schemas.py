from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from pydantic import BaseModel, Field


class DataAssetImportRequest(BaseModel):
    source_path: str = Field(min_length=1, max_length=1024)
    domains: list[str] = Field(default_factory=list)


@dataclass(frozen=True)
class DataAssetRecord:
    dataset_id: str
    title: str
    domain: str
    subdomain: str
    csv_path: str
    metadata_path: str
    source_name: str
    source_url: str
    format: str = "csv"
    row_count: int = 0
    column_count: int = 0
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class DataAssetImportResult:
    status: str
    assets_found: int
    assets_imported: int
    assets: list[DataAssetRecord]
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "assets_found": self.assets_found,
            "assets_imported": self.assets_imported,
            "assets": [asset.to_dict() for asset in self.assets],
            "errors": self.errors,
        }
