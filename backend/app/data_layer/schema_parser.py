from dataclasses import dataclass, field
from typing import Any

from app.data_analysis.schema import ColumnSchema, TableSchema
from app.semantic.loader import SemanticLayer


@dataclass(frozen=True)
class ParsedColumn(ColumnSchema):
    description: str = ""
    semantic_type: str | None = None


@dataclass(frozen=True)
class ParsedTable(TableSchema):
    columns: list[ParsedColumn] = field(default_factory=list)
    description: str = ""


class FieldDescriptionRegistry:
    def __init__(self, descriptions: dict[tuple[str, str], str]) -> None:
        self._descriptions = descriptions

    @classmethod
    def from_semantic_layer(cls, semantic_layer: SemanticLayer) -> "FieldDescriptionRegistry":
        descriptions: dict[tuple[str, str], str] = {}
        for table in semantic_layer.schema.get("tables", []):
            table_name = table["name"]
            for column in table.get("columns", []):
                descriptions[(table_name, column["name"])] = column.get("description", "")
        return cls(descriptions)

    def describe(self, *, table_name: str, column_name: str) -> str:
        return self._descriptions.get((table_name, column_name), "")


class SchemaParser:
    def __init__(self, *, field_registry: FieldDescriptionRegistry | None = None) -> None:
        self._field_registry = field_registry or FieldDescriptionRegistry({})

    def parse_table(self, *, table_name: str, columns: list[dict[str, Any]]) -> ParsedTable:
        parsed_columns = [
            ParsedColumn(
                name=column["name"],
                data_type=column.get("data_type", "UNKNOWN"),
                nullable=bool(column.get("nullable", True)),
                description=self._field_registry.describe(table_name=table_name, column_name=column["name"]),
            )
            for column in columns
        ]
        return ParsedTable(name=table_name, columns=parsed_columns)
