from __future__ import annotations

from pathlib import Path

from app.domain.loader import DomainConfigLoader
from app.domain.schemas import DomainConfig


class DomainKnowledgeRegistry:
    def __init__(self, domains: list[DomainConfig]) -> None:
        self._domains: dict[str, DomainConfig] = {}
        for domain in domains:
            self.register(domain)

    @classmethod
    def from_default_configs(cls) -> "DomainKnowledgeRegistry":
        return cls.from_config_dir(default_domain_config_dir())

    @classmethod
    def from_config_dir(cls, config_dir: Path) -> "DomainKnowledgeRegistry":
        return cls(DomainConfigLoader(config_dir).load_all())

    def register(self, domain: DomainConfig) -> None:
        if domain.domain_name in self._domains:
            raise ValueError(f"Domain already registered: {domain.domain_name}")
        self._domains[domain.domain_name] = domain

    def get_domain(self, domain_name: str) -> DomainConfig:
        try:
            return self._domains[domain_name]
        except KeyError as exc:
            raise KeyError(f"Domain is not registered: {domain_name}") from exc

    def list_domains(self) -> list[DomainConfig]:
        return [self._domains[name] for name in sorted(self._domains)]


def default_domain_config_dir() -> Path:
    return Path(__file__).resolve().parent / "configs"
