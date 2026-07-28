from __future__ import annotations

from app.agents.report_agent import ReportAgent
from app.analysis import AnalysisSkillEngine, AnalysisSkillInput, AnalysisSkillResult
from app.data.connectors import DataConnectorLayer, DataConnectorRegistry
from app.data_analysis.analyzer import AnalysisSummary, TrendAnalysis
from app.data_analysis.text_to_sql import SQLPlan
from app.domain.mapping import legacy_data_domain
from app.data_analysis.trace import AnalysisTrace
from app.domain import DomainKnowledgeRegistry, DomainRouter
from app.tools.chart_tool import ChartTool
from app.universal_analysis.schemas import UniversalAnalysisRequest, UniversalAnalysisResult
from app.workflow_templates import WorkflowTemplateRegistry, WorkflowTemplateSelector


class UniversalAnalysisOrchestrator:
    def __init__(
        self,
        *,
        domain_registry: DomainKnowledgeRegistry,
        domain_router: DomainRouter,
        workflow_template_registry: WorkflowTemplateRegistry,
        workflow_template_selector: WorkflowTemplateSelector,
        data_connector_registry: DataConnectorRegistry,
        data_connector_layer: DataConnectorLayer,
        analysis_skill_engine: AnalysisSkillEngine,
        chart_tool: ChartTool,
        report_agent: ReportAgent,
    ) -> None:
        self.domain_registry = domain_registry
        self.domain_router = domain_router
        self.workflow_template_registry = workflow_template_registry
        self.workflow_template_selector = workflow_template_selector
        self.data_connector_registry = data_connector_registry
        self.data_connector_layer = data_connector_layer
        self.analysis_skill_engine = analysis_skill_engine
        self.chart_tool = chart_tool
        self.report_agent = report_agent

    @classmethod
    def with_default_components(cls) -> "UniversalAnalysisOrchestrator":
        domain_registry = DomainKnowledgeRegistry.from_default_configs()
        domain_router = DomainRouter(domain_registry)
        template_registry = WorkflowTemplateRegistry.from_default_templates()
        data_connector_registry = DataConnectorRegistry.with_default_connectors()
        return cls(
            domain_registry=domain_registry,
            domain_router=domain_router,
            workflow_template_registry=template_registry,
            workflow_template_selector=WorkflowTemplateSelector(template_registry),
            data_connector_registry=data_connector_registry,
            data_connector_layer=DataConnectorLayer(data_connector_registry),
            analysis_skill_engine=AnalysisSkillEngine.with_default_skills(),
            chart_tool=ChartTool(),
            report_agent=ReportAgent(),
        )

    async def run(self, request: UniversalAnalysisRequest) -> UniversalAnalysisResult:
        trace = AnalysisTrace(workflow_name="universal_domain_analysis")

        domain_intent = self.domain_router.route(request.question)
        trace = trace.add_success("domain.route", domain=domain_intent.domain, intent=domain_intent.intent)

        workflow_template = self.workflow_template_selector.select(domain_intent)
        trace = trace.add_success(
            "workflow_template.select",
            template_name=workflow_template.template_name,
            skills=workflow_template.required_analysis_skills,
        )

        domain = self.domain_registry.get_domain(domain_intent.domain)
        selected_source = self.data_connector_registry.select_source(domain, request.data_sources)
        trace = trace.add_success(
            "data_source.select",
            source_id=selected_source.source_id,
            connector_type=selected_source.connector_type,
            reason=selected_source.reason,
        )

        data = await self.data_connector_layer.retrieve(selected_source.candidate, request.retrieval_request)
        trace = trace.add_success("data.retrieve", source_id=data.source_id, row_count=data.row_count)

        skill_names = workflow_template.required_analysis_skills
        trace = trace.add_success("analysis_skill.select", skills=skill_names)

        analysis_results = self.analysis_skill_engine.run(
            skill_names,
            AnalysisSkillInput(
                frame=data.frame,
                metric_column=request.metric_column,
                time_column=request.time_column,
                dimension_column=request.dimension_column,
            ),
        )
        trace = trace.add_success(
            "analysis.execute",
            results=[result.skill_name for result in analysis_results],
        )

        chart = await self.chart_tool.generate(data.frame, metric_column=request.metric_column)
        trace = trace.add_success("visualization.generate", chart_kind=chart.kind)

        report = await self.report_agent.generate(
            question=request.question,
            domain=legacy_data_domain(domain_intent.domain),
            sql_plan=self._sql_plan(request, data),
            analysis=self._legacy_analysis_summary(analysis_results, data.row_count),
            chart=chart,
        )
        trace = trace.add_success("report.generate", title=report.title)

        return UniversalAnalysisResult(
            question=request.question,
            domain_intent=domain_intent,
            workflow_template=workflow_template,
            selected_data_source=selected_source,
            data=data,
            analysis_results=analysis_results,
            chart=chart,
            report=report,
            trace=trace,
        )

    def _sql_plan(self, request: UniversalAnalysisRequest, data) -> SQLPlan:
        return SQLPlan(
            sql=data.query,
            table_name=request.retrieval_request.table_name or "selected_data",
            date_column=request.time_column,
            metric_column=request.metric_column,
        )

    def _legacy_analysis_summary(
        self,
        analysis_results: list[AnalysisSkillResult],
        row_count: int,
    ) -> AnalysisSummary:
        trend_result = next((result for result in analysis_results if result.skill_name == "trend"), None)
        if trend_result:
            trend = TrendAnalysis(
                direction=str(trend_result.summary["direction"]),
                change_rate=float(trend_result.summary["change_rate"]),
                first_value=float(trend_result.evidence["first_value"]),
                last_value=float(trend_result.evidence["last_value"]),
            )
        else:
            trend = TrendAnalysis(direction="flat", change_rate=0.0, first_value=0.0, last_value=0.0)

        anomaly_result = next((result for result in analysis_results if result.skill_name == "anomaly"), None)
        anomalies = []
        if anomaly_result:
            anomalies = list(anomaly_result.evidence.get("anomalies", []))
        return AnalysisSummary(trend=trend, anomalies=anomalies, row_count=row_count)
