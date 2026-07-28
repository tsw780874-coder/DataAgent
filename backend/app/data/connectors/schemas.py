from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class DataSourceCandidate:
    source_id: str
    name: str
    source_type: str
    connector_type: str
    config: dict[str, Any] = field(default_factory=dict)
    owner_user_id: str | None = None

    @classmethod
    def from_datasource_record(cls, record: Any) -> "DataSourceCandidate":
        source_type = str(record.type.value if hasattr(record.type, "value") else record.type)
        database_types = {"sqlite", "postgresql", "duckdb"}
        connector_type = "database" if source_type in database_types else source_type
        return cls(
            source_id=str(record.id),
            name=str(record.name),
            source_type=source_type,
            connector_type=connector_type,
            config=dict(record.config),
            owner_user_id=str(record.owner_user_id),
        )


@dataclass(frozen=True)
class DataSourceSelection:
    source_id: str
    connector_type: str
    candidate: DataSourceCandidate
    reason: str


@dataclass(frozen=True)
class DataRetrievalRequest:
    sql: str | None = None
    table_name: str | None = None
    query: str | None = None
    limit: int = 100
    parameters: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DataRetrievalResult:
    source_id: str
    connector_type: str
    query: str
    frame: pd.DataFrame

    @property
    def row_count(self) -> int:
        return int(len(self.frame))
