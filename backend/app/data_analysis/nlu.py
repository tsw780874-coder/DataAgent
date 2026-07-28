from dataclasses import dataclass

from app.data_analysis.domains import DataDomain


@dataclass(frozen=True)
class QueryIntent:
    question: str
    domain: DataDomain
    metric_hints: list[str]
    wants_trend: bool
    wants_anomaly_detection: bool


class NaturalLanguageUnderstanding:
    def parse(self, question: str, domain: DataDomain | None = None) -> QueryIntent:
        lowered = question.lower()
        selected_domain = domain or self._infer_domain(lowered)
        metric_hints = self._metric_hints(lowered)
        return QueryIntent(
            question=question,
            domain=selected_domain,
            metric_hints=metric_hints,
            wants_trend=any(word in lowered for word in ["趋势", "trend", "走势", "变化"]),
            wants_anomaly_detection=any(word in lowered for word in ["异常", "anomaly", "波动", "突增", "突降"]),
        )

    def _infer_domain(self, lowered: str) -> DataDomain:
        if any(word in lowered for word in ["收入", "订单", "经营", "销售", "利润", "revenue", "orders"]):
            return DataDomain.ENTERPRISE_OPERATIONS
        if any(word in lowered for word in ["金融", "经济", "利率", "通胀", "gdp", "market"]):
            return DataDomain.FINANCIAL_ECONOMICS
        if any(word in lowered for word in ["舆情", "热点", "情绪", "sentiment", "topic"]):
            return DataDomain.PUBLIC_SENTIMENT
        return DataDomain.ENTERPRISE_OPERATIONS

    def _metric_hints(self, lowered: str) -> list[str]:
        candidates = [
            ("revenue", ["收入", "销售", "销售额", "营收", "revenue", "sales"]),
            ("orders", ["订单", "orders"]),
            ("profit", ["利润", "profit"]),
            ("price", ["价格", "price"]),
            ("sentiment", ["情绪", "sentiment"]),
            ("mentions", ["热度", "声量", "mentions"]),
        ]
        return [metric for metric, words in candidates if any(word in lowered for word in words)]
