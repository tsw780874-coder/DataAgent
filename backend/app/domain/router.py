from __future__ import annotations

from dataclasses import dataclass, field

from app.domain.registry import DomainKnowledgeRegistry


@dataclass(frozen=True)
class DomainIntent:
    domain: str
    sub_domain: str = ""
    intent: str = "general_analysis"
    analysis_types: list[str] = field(default_factory=list)
    confidence: float = 0.0
    routing_strategy: str = "keyword_fallback"


class DomainRouter:
    generic_hot_keywords = ("头条", "热点", "热搜", "热榜", "热门", "最火", "火热", "新闻")

    def __init__(self, registry: DomainKnowledgeRegistry) -> None:
        self.registry = registry

    def route(self, user_query: str) -> DomainIntent:
        query = user_query.lower()
        best_domain = None
        best_score = 0

        for domain in self.registry.list_domains():
            score = sum(1 for keyword in domain.keywords if keyword.lower() in query)
            if score > best_score:
                best_domain = domain
                best_score = score

        if best_domain is None and any(keyword in query for keyword in self.generic_hot_keywords):
            entertainment = self.registry.get_domain("entertainment")
            return DomainIntent(
                domain=entertainment.domain_name,
                sub_domain="hot_topics",
                intent=self._infer_intent(query),
                analysis_types=self._infer_analysis_types(query, entertainment.analysis_types),
                confidence=0.65,
            )

        if best_domain is None:
            fallback = self.registry.list_domains()[0]
            return DomainIntent(
                domain=fallback.domain_name,
                analysis_types=fallback.analysis_types[:1],
                confidence=0.2,
            )

        return DomainIntent(
            domain=best_domain.domain_name,
            sub_domain=self._infer_sub_domain(query),
            intent=self._infer_intent(query),
            analysis_types=self._infer_analysis_types(query, best_domain.analysis_types),
            confidence=min(0.5 + best_score * 0.1, 0.9),
        )

    def _infer_sub_domain(self, query: str) -> str:
        if "新能源" in query or "汽车" in query:
            return "automobile"
        if "股票" in query or "股价" in query:
            return "equity"
        if "游戏" in query or "手游" in query or "端游" in query:
            return "market_trend"
        if "疾病" in query or "药物" in query or "临床" in query:
            return "research"
        return ""

    def _infer_intent(self, query: str) -> str:
        if "原因" in query or "为什么" in query or "下降" in query:
            return "root_cause_analysis"
        if "趋势" in query or "变化" in query or "增长" in query or "火热" in query or "热门" in query or "最新" in query or "最火" in query or "热点" in query or "头条" in query or "热搜" in query or "热榜" in query:
            return "trend_analysis"
        if "对比" in query or "比较" in query:
            return "comparison_analysis"
        if "预测" in query or "forecast" in query:
            return "forecast_analysis"
        if "舆情" in query or "情绪" in query or "热度" in query:
            return "sentiment_analysis"
        return "general_analysis"

    def _infer_analysis_types(self, query: str, configured_types: list[str]) -> list[str]:
        matched: list[str] = []
        if "趋势" in query or "变化" in query or "增长" in query or "下降" in query or "火热" in query or "热门" in query or "最火" in query or "热点" in query or "头条" in query or "热搜" in query or "热榜" in query:
            matched.append("trend")
        if "对比" in query or "比较" in query or "竞争" in query:
            matched.append("comparison")
        if "原因" in query or "为什么" in query or "下降" in query:
            matched.append("root_cause")
        if "预测" in query:
            matched.append("forecast")
        if "舆情" in query or "情绪" in query or "热度" in query or "口碑" in query:
            matched.append("sentiment")
        if "热门" in query or "排行" in query or "榜单" in query or "火热" in query or "最火" in query or "热点" in query or "头条" in query or "热搜" in query or "热榜" in query:
            matched.append("ranking")

        allowed = set(configured_types)
        filtered = [item for item in matched if item in allowed]
        return filtered or configured_types[:1]
