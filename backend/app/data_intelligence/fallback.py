from __future__ import annotations

from app.data_intelligence.schemas import DataAcquisitionPlan, FallbackResult, RetrievalFailure


class FallbackStrategy:
    def build_response(self, *, plan: DataAcquisitionPlan, failures: list[RetrievalFailure]) -> FallbackResult:
        failed_sources = {failure.source_type for failure in failures}
        suggestions = [
            "启用或修复企业数据源连接",
            "接入对应领域的专业 API",
            "启用在线搜索 Provider 并确认 Key 可用",
            "上传本地知识库文档并建立 RAG 索引",
        ]
        if failed_sources:
            suggestions.insert(0, f"优先检查失败数据源：{', '.join(sorted(failed_sources))}")
        return FallbackResult(
            status="data_unavailable",
            message="当前问题缺少可验证的真实数据，系统不会生成离线模拟结论。",
            required_sources=[
                {
                    "level": source.level.value,
                    "source_type": source.source_type,
                    "purpose": source.purpose,
                    "freshness_days": source.freshness_days,
                }
                for source in plan.required_sources
            ],
            suggestions=suggestions,
            fake_data_used=False,
        )
