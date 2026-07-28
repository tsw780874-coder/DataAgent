from abc import ABC, abstractmethod
import json
import sqlite3

from app.semantic.models import BusinessRule, MetricDefinition


class SemanticRepository(ABC):
    @abstractmethod
    def list_metric_definitions(self) -> list[MetricDefinition]:
        """Return all stored metric definitions."""

    @abstractmethod
    def list_business_rules(self) -> list[BusinessRule]:
        """Return all stored business rules."""


class SQLiteSemanticRepository(SemanticRepository):
    def __init__(self, *, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def initialize(self) -> None:
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS semantic_metrics (
                name TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            )
            """
        )
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS semantic_business_rules (
                name TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            )
            """
        )
        self._connection.commit()

    def save_from_layer(self, semantic_layer: object) -> None:
        for metric in semantic_layer.list_metric_definitions():
            self.save_metric_definition(metric)
        for rule in semantic_layer.list_business_rules():
            self.save_business_rule(rule)

    def save_metric_definition(self, metric: MetricDefinition) -> None:
        self._connection.execute(
            "INSERT OR REPLACE INTO semantic_metrics(name, payload) VALUES (?, ?)",
            (metric.name, json.dumps(metric.to_dict(), ensure_ascii=False)),
        )
        self._connection.commit()

    def save_business_rule(self, rule: BusinessRule) -> None:
        self._connection.execute(
            "INSERT OR REPLACE INTO semantic_business_rules(name, payload) VALUES (?, ?)",
            (rule.name, json.dumps(rule.to_dict(), ensure_ascii=False)),
        )
        self._connection.commit()

    def list_metric_definitions(self) -> list[MetricDefinition]:
        rows = self._connection.execute("SELECT payload FROM semantic_metrics ORDER BY name").fetchall()
        return [MetricDefinition.from_dict(json.loads(row[0])) for row in rows]

    def list_business_rules(self) -> list[BusinessRule]:
        rows = self._connection.execute("SELECT payload FROM semantic_business_rules ORDER BY name").fetchall()
        return [BusinessRule.from_dict(json.loads(row[0])) for row in rows]
