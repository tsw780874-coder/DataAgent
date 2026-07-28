from __future__ import annotations

from typing import Any

from app.data_intelligence.schemas import DataAcquisitionPlan, RequiredDataSource, RetrievalLevel


class DataAcquisitionPlanner:
    realtime_keywords = ("当前", "当下", "最近", "最新", "最火", "热门", "热点", "热搜", "热榜", "头条", "趋势")
    citation_domains = {"finance", "gaming", "entertainment", "healthcare", "technology", "sports", "travel"}

    def plan(self, *, question: str, domain_intent: Any) -> DataAcquisitionPlan:
        domain = str(getattr(domain_intent, "domain", "enterprise") or "enterprise")
        intent = str(getattr(domain_intent, "intent", "general_analysis") or "general_analysis")
        analysis_types = list(getattr(domain_intent, "analysis_types", None) or [])
        query = question.strip()
        if self._is_realtime(query):
            analysis_types = self._append(analysis_types, ["trend"])
        if any(keyword in query for keyword in ("最火", "排行", "榜单", "热榜", "热门")):
            analysis_types = self._append(analysis_types, ["ranking"])

        requires_citations = domain in self.citation_domains or self._is_realtime(query)
        return DataAcquisitionPlan(
            question=query,
            domain=domain,
            intent=intent,
            analysis_skills=analysis_types or ["trend"],
            required_sources=[
                RequiredDataSource(RetrievalLevel.ENTERPRISE, "database", "structured_enterprise_data", required=False),
                RequiredDataSource(RetrievalLevel.DOMAIN, "domain_api", "professional_domain_data", required=False),
                RequiredDataSource(RetrievalLevel.WEB_SEARCH, "web_search", self._web_purpose(domain), freshness_days=7, required=False),
                RequiredDataSource(RetrievalLevel.RAG, "vector", "local_knowledge_retrieval", required=False),
            ],
            requires_citations=requires_citations,
            parallel=True,
        )

    def _is_realtime(self, question: str) -> bool:
        return any(keyword in question for keyword in self.realtime_keywords)

    def _web_purpose(self, domain: str) -> str:
        return {
            "gaming": "current_popularity",
            "finance": "market_events",
            "entertainment": "public_attention",
            "technology": "industry_trend",
        }.get(domain, "realtime_context")

    def _append(self, current: list[str], items: list[str]) -> list[str]:
        merged = current[:]
        for item in items:
            if item not in merged:
                merged.append(item)
        return merged
