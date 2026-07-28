from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from app.analysis import AnalysisSkillResult
from app.data_analysis.charts import ChartSpec
from app.data_analysis.report import AnalysisReport, ReportSection


@dataclass(frozen=True)
class Citation:
    title: str
    url: str
    source: str
    published_at: str | None = None
    snippet: str = ""


def summarize_online_sources(frame: pd.DataFrame) -> AnalysisSkillResult:
    if frame.empty:
        raise ValueError("Online search analysis requires real search results")
    sources = _citations(frame)
    return AnalysisSkillResult(
        skill_name="source_grounded_summary",
        summary={
            "source_count": len(sources),
            "top_titles": [source.title for source in sources[:5]],
        },
        evidence={
            "sources": [source.__dict__ for source in sources],
        },
        warnings=[],
    )


def online_source_chart(frame: pd.DataFrame) -> ChartSpec:
    return ChartSpec(
        kind="source_list",
        x=None,
        y="credibility_score",
        title="在线来源列表",
        data=frame.to_dict(orient="records"),
    )


def online_search_report(*, question: str, frame: pd.DataFrame, analysis: AnalysisSkillResult) -> AnalysisReport:
    citations = analysis.evidence.get("sources", [])
    source_lines = "\n".join(
        f"- [{item.get('title')}]({item.get('url')})｜来源：{item.get('source')}｜摘要：{item.get('snippet')}"
        for item in citations
    )
    return AnalysisReport(
        title="在线搜索数据分析报告",
        summary=f"基于 {len(frame)} 条真实在线搜索结果，对问题“{question}”完成来源约束分析。结论必须结合下方引用来源阅读。",
        sections=[
            ReportSection("来源引用", source_lines or "暂无可引用来源。"),
            ReportSection("分析方法", "系统通过 Data Requirement Planner 判断数据需求，使用在线搜索 Connector 获取真实来源，并保留引用以降低幻觉风险。"),
            ReportSection("安全边界", "当前报告只总结来源信息，不生成无来源事实断言；高风险领域需结合专业数据源进一步验证。"),
        ],
    )


def citations_from_frame(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return [source.__dict__ for source in _citations(frame)]


def _citations(frame: pd.DataFrame) -> list[Citation]:
    records = frame.to_dict(orient="records")
    citations: list[Citation] = []
    for item in records:
        citations.append(
            Citation(
                title=str(item.get("title") or ""),
                url=str(item.get("url") or ""),
                source=str(item.get("source") or ""),
                published_at=item.get("published_at"),
                snippet=str(item.get("snippet") or ""),
            )
        )
    return citations
