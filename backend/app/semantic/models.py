from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class MetricCalculationRule:
    expression: str
    aggregation: str
    filters: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class MetricDefinition:
    name: str
    domain: str
    label: str
    source_table: str
    source_column: str
    calculation: MetricCalculationRule
    aliases: list[str] = field(default_factory=list)
    description: str = ""

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "MetricDefinition":
        calculation = payload.get("calculation") or {}
        return cls(
            name=payload["name"],
            domain=payload["domain"],
            label=payload.get("label", payload["name"]),
            source_table=payload["source_table"],
            source_column=payload["source_column"],
            aliases=list(payload.get("aliases", [])),
            description=payload.get("description", ""),
            calculation=MetricCalculationRule(
                expression=calculation.get("expression")
                or f"{payload.get('aggregation', 'sum').upper()}({payload['source_column']})",
                aggregation=calculation.get("aggregation") or payload.get("aggregation", "sum"),
                filters=list(calculation.get("filters", [])),
            ),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "domain": self.domain,
            "label": self.label,
            "source_table": self.source_table,
            "source_column": self.source_column,
            "aliases": list(self.aliases),
            "description": self.description,
            "calculation": {
                "expression": self.calculation.expression,
                "aggregation": self.calculation.aggregation,
                "filters": list(self.calculation.filters),
            },
        }


@dataclass(frozen=True)
class BusinessRule:
    name: str
    domain: str
    description: str
    severity: str = "required"

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "BusinessRule":
        return cls(
            name=payload["name"],
            domain=payload["domain"],
            description=payload.get("description", ""),
            severity=payload.get("severity", "required"),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "domain": self.domain,
            "description": self.description,
            "severity": self.severity,
        }


@dataclass(frozen=True)
class ResolvedBusinessTerm:
    term: str
    metric: MetricDefinition
    source_table: str
    source_column: str
