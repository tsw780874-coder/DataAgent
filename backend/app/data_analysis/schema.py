from dataclasses import dataclass, field


@dataclass(frozen=True)
class ColumnSchema:
    name: str
    data_type: str
    nullable: bool = True


@dataclass(frozen=True)
class TableSchema:
    name: str
    columns: list[ColumnSchema] = field(default_factory=list)

    def column_names(self) -> list[str]:
        return [column.name for column in self.columns]


@dataclass(frozen=True)
class DataSourceSchema:
    tables: list[TableSchema] = field(default_factory=list)

    def find_table_with_columns(self, required_any: set[str]) -> TableSchema | None:
        for table in self.tables:
            columns = set(table.column_names())
            if columns & required_any:
                return table
        return self.tables[0] if self.tables else None
