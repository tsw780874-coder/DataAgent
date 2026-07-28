from pathlib import Path
from typing import Any

import yaml

from app.data_analysis.schema import ColumnSchema, DataSourceSchema, TableSchema
from app.semantic.models import BusinessRule, MetricDefinition, ResolvedBusinessTerm
from app.semantic.repository import SemanticRepository


class SemanticLayer:
    def __init__(
        self,
        *,
        schema: dict[str, Any],
        metrics: list[MetricDefinition],
        business_rules: list[BusinessRule],
    ) -> None:
        self.schema = schema
        self._metrics = {metric.name: metric for metric in metrics}
        self._business_rules = {rule.name: rule for rule in business_rules}
        self.metrics = {"metrics": [metric.to_dict() for metric in metrics]}
        self.business_rules = {"rules": [rule.to_dict() for rule in business_rules]}

    @classmethod
    def from_directory(cls, directory: str) -> "SemanticLayer":
        root = Path(directory)
        schema = cls._read_yaml(root / "schema.yaml")
        metrics_payload = cls._read_yaml(root / "metrics.yaml")
        rules_payload = cls._read_yaml(root / "business_rules.yaml")
        return cls(
            schema=schema,
            metrics=[MetricDefinition.from_dict(metric) for metric in metrics_payload.get("metrics", [])],
            business_rules=[BusinessRule.from_dict(rule) for rule in rules_payload.get("rules", [])],
        )

    @classmethod
    def from_repository(cls, repository: SemanticRepository, *, schema: dict[str, Any] | None = None) -> "SemanticLayer":
        return cls(
            schema=schema or {"tables": []},
            metrics=repository.list_metric_definitions(),
            business_rules=repository.list_business_rules(),
        )

    def get_metric_definition(self, name: str) -> MetricDefinition:
        try:
            return self._metrics[name]
        except KeyError as exc:
            raise KeyError(f"Metric definition not found: {name}") from exc

    def get_business_rule(self, name: str) -> BusinessRule:
        try:
            return self._business_rules[name]
        except KeyError as exc:
            raise KeyError(f"Business rule not found: {name}") from exc

    def resolve_business_term(self, term: str, *, domain: str) -> ResolvedBusinessTerm:
        normalized = term.casefold()
        for metric in self._metrics.values():
            if metric.domain != domain:
                continue
            candidates = [metric.name, metric.label, metric.source_column, *metric.aliases]
            if any(normalized == candidate.casefold() for candidate in candidates):
                return ResolvedBusinessTerm(
                    term=term,
                    metric=metric,
                    source_table=metric.source_table,
                    source_column=metric.source_column,
                )
        raise KeyError(f"Business term not resolved: {term}")

    def list_metric_definitions(self) -> list[MetricDefinition]:
        return list(self._metrics.values())

    def list_business_rules(self) -> list[BusinessRule]:
        return list(self._business_rules.values())

    def context_for_domain(self, domain: str) -> dict[str, Any]:
        tables = [table for table in self.schema.get("tables", []) if table.get("domain") == domain]
        metrics = {
            metric.name: metric.to_dict()
            for metric in self._metrics.values()
            if metric.domain == domain
        }
        rules = [
            rule.to_dict()
            for rule in self._business_rules.values()
            if rule.domain == domain
        ]
        return {"tables": tables, "metrics": metrics, "business_rules": rules}

    def to_data_source_schema(self, domain: str) -> DataSourceSchema:
        tables = []
        for table in self.context_for_domain(domain)["tables"]:
            tables.append(
                TableSchema(
                    name=table["name"],
                    columns=[
                        ColumnSchema(
                            name=column["name"],
                            data_type=column.get("data_type", "UNKNOWN"),
                            nullable=bool(column.get("nullable", True)),
                        )
                        for column in table.get("columns", [])
                    ],
                )
            )
        return DataSourceSchema(tables=tables)

    @staticmethod
    def _read_yaml(path: Path) -> dict[str, Any]:
        with path.open("r", encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}
