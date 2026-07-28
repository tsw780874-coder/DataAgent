from dataclasses import dataclass, field

from app.data_analysis.analyzer import AnalysisSummary
from app.data_analysis.charts import ChartSpec
from app.data_analysis.domains import DataDomain
from app.data_analysis.text_to_sql import SQLPlan


@dataclass(frozen=True)
class ReportSection:
    heading: str
    body: str


@dataclass(frozen=True)
class AnalysisReport:
    title: str
    summary: str
    sections: list[ReportSection] = field(default_factory=list)


class ReportGenerator:
    def generate(
        self,
        *,
        question: str,
        domain: DataDomain,
        sql_plan: SQLPlan,
        analysis: AnalysisSummary,
        chart: ChartSpec,
    ) -> AnalysisReport:
        title = self._title(question, sql_plan)
        anomaly_text = (
            f"检测到 {len(analysis.anomalies)} 个异常点。"
            if analysis.anomalies
            else "未检测到显著异常点。"
        )
        summary = (
            f"基于真实数据源表 {sql_plan.table_name} 的 {sql_plan.metric_column} 字段完成分析；"
            f"趋势方向为 {analysis.trend.direction}，变化率为 {analysis.trend.change_rate:.2%}。"
            f"{anomaly_text}"
        )
        return AnalysisReport(
            title=title,
            summary=summary,
            sections=[
                ReportSection("数据来源", f"领域：{domain.value}；查询表：{sql_plan.table_name}。"),
                ReportSection("分析方法", "通过受限只读 SQL 查询真实数据，并使用 Pandas 完成趋势与异常检测。"),
                ReportSection("图表", f"建议图表类型：{chart.kind}；指标字段：{sql_plan.metric_column}。"),
            ],
        )

    def _title(self, question: str, sql_plan: SQLPlan) -> str:
        if "销售" in question or "sales" in question.lower():
            return "销售趋势与下降原因分析报告"
        if "收入" in question or sql_plan.metric_column.lower() == "revenue":
            return "收入趋势与异常分析报告"
        return f"{sql_plan.metric_column} 数据分析报告"
