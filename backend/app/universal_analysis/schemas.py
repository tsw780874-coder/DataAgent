from __future__ import annotations

from dataclasses import dataclass

from app.analysis import AnalysisSkillResult
from app.data.connectors import DataRetrievalRequest, DataRetrievalResult, DataSourceCandidate
from app.data.connectors.schemas import DataSourceSelection
from app.data_analysis.charts import ChartSpec
from app.data_analysis.report import AnalysisReport
from app.data_analysis.trace import AnalysisTrace
from app.domain import DomainIntent
from app.workflow_templates import WorkflowTemplate


@dataclass(frozen=True)
class UniversalAnalysisRequest:
    question: str
    data_sources: list[DataSourceCandidate]
    retrieval_request: DataRetrievalRequest
    metric_column: str = "metric"
    time_column: str | None = None
    dimension_column: str | None = None


@dataclass(frozen=True)
class UniversalAnalysisResult:
    question: str
    domain_intent: DomainIntent
    workflow_template: WorkflowTemplate
    selected_data_source: DataSourceSelection
    data: DataRetrievalResult
    analysis_results: list[AnalysisSkillResult]
    chart: ChartSpec
    report: AnalysisReport
    trace: AnalysisTrace
