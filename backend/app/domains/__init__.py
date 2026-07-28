"""Domain plugin architecture for Universal Data Analyst Agent."""

from app.domains.base import AnalysisTemplate, DomainPlugin
from app.domains.enterprise import EnterpriseDomainPlugin
from app.domains.placeholders import FutureDomainPlugin
from app.domains.registry import DomainRegistry, create_default_domain_registry

__all__ = [
    "AnalysisTemplate",
    "DomainPlugin",
    "DomainRegistry",
    "EnterpriseDomainPlugin",
    "FutureDomainPlugin",
    "create_default_domain_registry",
]
