from __future__ import annotations

from collections.abc import Callable

from app.data.connectors.base import DataConnector
from app.data.connectors.configurable_external import ConfigurableExternalHttpJsonConnector
from app.data.connectors.database import DatabaseConnector
from app.data.connectors.external import ExternalConnectorPlaceholder
from app.data.connectors.file import FileConnector
from app.data.connectors.news_search import NewsSearchConnector
from app.data.connectors.schemas import DataSourceCandidate, DataSourceSelection
from app.data.connectors.web_search import WebSearchConnector
from app.domain import DomainConfig

ConnectorFactory = Callable[[DataSourceCandidate], DataConnector]


def _placeholder_factory(connector_type: str) -> ConnectorFactory:
    def _build(candidate: DataSourceCandidate) -> DataConnector:
        return ExternalConnectorPlaceholder(connector_type=connector_type, candidate=candidate)
    return _build


class DataConnectorRegistry:
    def __init__(self) -> None:
        self._factories: dict[str, ConnectorFactory] = {}

    @classmethod
    def with_default_connectors(cls) -> "DataConnectorRegistry":
        registry = cls()
        registry.register("database", DatabaseConnector)
        registry.register("external_http_json", ConfigurableExternalHttpJsonConnector)
        registry.register("file", FileConnector)
        registry.register("web_search", WebSearchConnector)
        registry.register("news_search", NewsSearchConnector)
        for connector_type in ["api", "crawler", "vector", "news_api", "stock_api", "sports_api"]:
            registry.register(connector_type, _placeholder_factory(connector_type))
        return registry

    def register(self, connector_type: str, factory: ConnectorFactory) -> None:
        if connector_type in self._factories:
            raise ValueError(f"Data connector already registered: {connector_type}")
        self._factories[connector_type] = factory

    def create_connector(self, candidate: DataSourceCandidate) -> DataConnector:
        try:
            return self._factories[candidate.connector_type](candidate)
        except KeyError as exc:
            raise KeyError(f"Data connector is not registered: {candidate.connector_type}") from exc

    def list_connector_types(self) -> list[str]:
        return sorted(self._factories)

    def select_source(self, domain: DomainConfig, candidates: list[DataSourceCandidate]) -> DataSourceSelection:
        for required_source in domain.data_sources:
            for candidate in candidates:
                if self._matches(required_source, candidate):
                    return DataSourceSelection(
                        source_id=candidate.source_id,
                        connector_type=candidate.connector_type,
                        candidate=candidate,
                        reason=f"matched domain required source: {required_source}",
                    )
        if candidates:
            candidate = candidates[0]
            return DataSourceSelection(
                source_id=candidate.source_id,
                connector_type=candidate.connector_type,
                candidate=candidate,
                reason="fallback to first available data source",
            )
        raise ValueError(f"No available data source for domain: {domain.domain_name}")

    def _matches(self, required_source: str, candidate: DataSourceCandidate) -> bool:
        if required_source == candidate.connector_type or required_source == candidate.source_type:
            return True
        if required_source == "database" and candidate.connector_type == "database":
            return True
        return False
