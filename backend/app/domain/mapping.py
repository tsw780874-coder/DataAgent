"""Shared domain-name to DataDomain enum mapping.

Used by both UniversalAnalysisOrchestrator and the universal_analysis API route.
Single source of truth — previously duplicated in two files.
"""

from __future__ import annotations

from app.data_analysis.domains import DataDomain

_DOMAIN_MAPPING: dict[str, DataDomain] = {
    "enterprise": DataDomain.ENTERPRISE_OPERATIONS,
    "finance": DataDomain.FINANCIAL_ECONOMICS,
    "entertainment": DataDomain.PUBLIC_SENTIMENT,
    "ecommerce": DataDomain.ECOMMERCE,
    "healthcare": DataDomain.HEALTHCARE,
    "education": DataDomain.EDUCATION,
    "gaming": DataDomain.GAMING,
    "technology": DataDomain.TECHNOLOGY,
    "sports": DataDomain.SPORTS,
    "travel": DataDomain.TRAVEL,
    "human_resources": DataDomain.HUMAN_RESOURCES,
    "general": DataDomain.GENERAL,
}


def legacy_data_domain(domain_name: str) -> DataDomain:
    """Map a domain config name to its DataDomain enum value."""
    return _DOMAIN_MAPPING.get(domain_name, DataDomain.ENTERPRISE_OPERATIONS)
