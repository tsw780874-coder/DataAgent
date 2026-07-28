from dataclasses import dataclass

from typing import Any

from app.data_analysis.nlu import QueryIntent
from app.data_analysis.schema import DataSourceSchema, TableSchema


@dataclass(frozen=True)
class SQLPlan:
    sql: str
    table_name: str
    date_column: str | None
    metric_column: str
    execution_metric_alias: str = "metric"


class TextToSQLTranslator:
    def translate(
        self,
        intent: QueryIntent,
        schema: DataSourceSchema,
        *,
        semantic_context: dict[str, Any] | None = None,
    ) -> SQLPlan:
        semantic_metric = self._select_semantic_metric(intent, semantic_context)
        table = self._select_table(intent, schema, semantic_metric)
        if table is None:
            raise ValueError("No analyzable tables found in data source schema")

        date_column = self._select_date_column(table)
        metric_column = self._select_metric_column(intent, table, semantic_metric)
        quoted_table = self._quote_identifier(table.name)
        quoted_metric = self._quote_identifier(metric_column)

        if date_column:
            quoted_date = self._quote_identifier(date_column)
            sql = (
                f"SELECT {quoted_date} AS date, {quoted_metric} AS metric "
                f"FROM {quoted_table} "
                f"WHERE {quoted_metric} IS NOT NULL "
                f"ORDER BY {quoted_date} ASC "
                f"LIMIT 1000"
            )
        else:
            sql = (
                f"SELECT {quoted_metric} AS metric "
                f"FROM {quoted_table} "
                f"WHERE {quoted_metric} IS NOT NULL "
                f"LIMIT 1000"
            )
        return SQLPlan(sql=sql, table_name=table.name, date_column=date_column, metric_column=metric_column)

    def _select_table(
        self,
        intent: QueryIntent,
        schema: DataSourceSchema,
        semantic_metric: dict[str, Any] | None = None,
    ) -> TableSchema | None:
        if semantic_metric:
            table_name = semantic_metric.get("source_table")
            for table in schema.tables:
                if table.name == table_name:
                    return table
        hints = set(intent.metric_hints)
        for table in schema.tables:
            column_names = set(table.column_names())
            if hints & column_names:
                return table
        return schema.find_table_with_columns(hints)

    def _select_date_column(self, table: TableSchema) -> str | None:
        for name in table.column_names():
            lowered = name.lower()
            if lowered in {"date", "day", "dt", "timestamp", "created_at"} or "date" in lowered:
                return name
        return None

    def _select_metric_column(
        self,
        intent: QueryIntent,
        table: TableSchema,
        semantic_metric: dict[str, Any] | None = None,
    ) -> str:
        if semantic_metric and semantic_metric.get("source_column") in table.column_names():
            return semantic_metric["source_column"]
        column_names = table.column_names()
        for hint in intent.metric_hints:
            if hint in column_names:
                return hint
        numeric_markers = {"int", "real", "numeric", "float", "double", "decimal"}
        for column in table.columns:
            if any(marker in column.data_type.lower() for marker in numeric_markers):
                return column.name
        raise ValueError(f"No numeric metric column found for table: {table.name}")

    def _select_semantic_metric(
        self,
        intent: QueryIntent,
        semantic_context: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        if not semantic_context:
            return None
        metrics = semantic_context.get("metrics", {})
        for metric in metrics.values():
            metric_text = " ".join(
                str(metric.get(key, "")) for key in ("name", "label", "source_column")
            ).lower()
            if any(hint.lower() in metric_text for hint in intent.metric_hints):
                return metric
        return None

    def _quote_identifier(self, identifier: str) -> str:
        return '"' + identifier.replace('"', '""') + '"'
