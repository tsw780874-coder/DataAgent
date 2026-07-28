from __future__ import annotations

from app.data_requirements.schemas import DataRequirementPlan, RequiredDataSource
from app.domain import DomainKnowledgeRegistry, DomainRouter
from app.domain.router import DomainIntent


class DataRequirementPlanner:
    realtime_keywords = (
        "当下",
        "当前",
        "最近",
        "最新",
        "火热",
        "热门",
        "最火",
        "热点",
        "热搜",
        "热榜",
        "头条",
        "热度",
        "舆情",
        "新闻",
        "趋势",
    )
    citation_domains = {"gaming", "entertainment", "healthcare", "technology", "finance", "sports", "travel"}

    def __init__(self, *, domain_router: DomainRouter, domain_registry: DomainKnowledgeRegistry) -> None:
        self.domain_router = domain_router
        self.domain_registry = domain_registry

    @classmethod
    def with_default_components(cls) -> "DataRequirementPlanner":
        registry = DomainKnowledgeRegistry.from_default_configs()
        return cls(domain_router=DomainRouter(registry), domain_registry=registry)

    def plan(self, question: str) -> DataRequirementPlan:
        normalized_question = question.strip()
        domain_intent = self.domain_router.route(normalized_question)
        domain = self.domain_registry.get_domain(domain_intent.domain)
        intent = domain_intent.intent
        sources = self._required_sources(
            question=normalized_question,
            domain_name=domain.domain_name,
            configured_sources=domain.data_sources,
        )
        analysis_skills = self._analysis_skills(
            question=normalized_question,
            domain_name=domain.domain_name,
            intent=domain_intent,
        )
        requires_citations = self._requires_citations(
            question=normalized_question,
            domain_name=domain.domain_name,
            sources=sources,
        )
        return DataRequirementPlan(
            question=normalized_question,
            domain_intent=domain_intent,
            intent=intent,
            required_sources=sources,
            analysis_skills=analysis_skills,
            requires_citations=requires_citations,
            notes=self._notes(domain_name=domain.domain_name, requires_citations=requires_citations),
        )

    def _required_sources(
        self,
        *,
        question: str,
        domain_name: str,
        configured_sources: list[str],
    ) -> list[RequiredDataSource]:
        query = question.lower()
        configured = set(configured_sources)

        if domain_name == "healthcare":
            return [
                RequiredDataSource(source_type="web_search", purpose="recent_research", freshness_days=90),
                RequiredDataSource(source_type="vector", purpose="knowledge_retrieval", freshness_days=None),
            ]

        if self._is_realtime_question(query) and {"web_search", "news_search", "news_api"} & configured:
            sources = [RequiredDataSource(source_type="web_search", purpose=self._online_purpose(domain_name), freshness_days=7)]
            if "news_search" in configured or "news_api" in configured:
                sources.append(RequiredDataSource(source_type="news_search", purpose="market_events", freshness_days=30, required=False))
            return sources

        if "stock_api" in configured and ("股票" in question or "股价" in question or "指数" in question):
            return [
                RequiredDataSource(source_type="stock_api", purpose="market_price_history", freshness_days=30),
                RequiredDataSource(source_type="news_search", purpose="market_events", freshness_days=30, required=False),
            ]

        if "database" in configured:
            return [RequiredDataSource(source_type="database", purpose="structured_business_data")]
        if "file" in configured:
            return [RequiredDataSource(source_type="file", purpose="uploaded_dataset")]
        if configured_sources:
            return [RequiredDataSource(source_type=configured_sources[0], purpose="domain_data")]
        return []

    def _analysis_skills(self, *, question: str, domain_name: str, intent: DomainIntent) -> list[str]:
        skills = list(dict.fromkeys(intent.analysis_types))
        query = question.lower()

        if intent.intent == "root_cause_analysis":
            skills = self._append(skills, ["root_cause", "trend"])
        if self._is_realtime_question(query):
            skills = self._append(skills, ["trend"])
        if "热门" in query or "火热" in query or "最火" in query or "热点" in query or "热搜" in query or "热榜" in query or "头条" in query or "排行" in query or "榜单" in query:
            skills = self._append(skills, ["ranking"])
        if domain_name in {"gaming", "entertainment"} and self._is_realtime_question(query):
            skills = self._append(skills, ["sentiment"])
        if domain_name == "healthcare":
            skills = self._append(skills, ["trend", "summarization"])

        return skills or ["trend"]

    def _requires_citations(self, *, question: str, domain_name: str, sources: list[RequiredDataSource]) -> bool:
        if domain_name in self.citation_domains:
            return True
        if any(source.source_type in {"web_search", "news_search", "vector"} for source in sources):
            return True
        return self._is_realtime_question(question.lower())

    def _notes(self, *, domain_name: str, requires_citations: bool) -> list[str]:
        notes = []
        if requires_citations:
            notes.append("报告必须展示真实来源引用。")
        if domain_name == "healthcare":
            notes.append("医疗科研分析不得替代专业医疗建议。")
        if domain_name == "finance":
            notes.append("金融分析不得输出投资建议。")
        return notes

    def _is_realtime_question(self, query: str) -> bool:
        return any(keyword in query for keyword in self.realtime_keywords)

    def _online_purpose(self, domain_name: str) -> str:
        return {
            "gaming": "current_popularity",
            "entertainment": "public_attention",
            "technology": "industry_trend",
            "finance": "market_events",
            "sports": "current_events",
            "travel": "travel_trend",
        }.get(domain_name, "realtime_context")

    def _append(self, current: list[str], items: list[str]) -> list[str]:
        merged = current[:]
        for item in items:
            if item not in merged:
                merged.append(item)
        return merged
