from time import perf_counter

from app.agents.report_agent import ReportAgent
from app.agents.sql_agent import SQLAgent
from app.data_analysis.datasource import DataSource
from app.data_analysis.domains import DataDomain
from app.data_analysis.nlu import NaturalLanguageUnderstanding
from app.data_analysis.plan import AnalysisPlan
from app.data_analysis.pipeline import DataAnalysisResult
from app.data_analysis.trace import AnalysisTrace
from app.observability.trace import AgentTraceRecorder
from app.tools.chart_tool import ChartTool
from app.tools.python_analysis_tool import PythonAnalysisTool


class AnalystAgent:
    def __init__(
        self,
        *,
        sql_agent: SQLAgent,
        python_tool: PythonAnalysisTool,
        chart_tool: ChartTool,
        report_agent: ReportAgent,
        nlu: NaturalLanguageUnderstanding | None = None,
        trace_recorder: AgentTraceRecorder | None = None,
    ) -> None:
        self._sql_agent = sql_agent
        self._python_tool = python_tool
        self._chart_tool = chart_tool
        self._report_agent = report_agent
        self._nlu = nlu or NaturalLanguageUnderstanding()
        self._trace_recorder = trace_recorder

    async def analyze(
        self,
        *,
        question: str,
        datasource: DataSource,
        domain: DataDomain = DataDomain.ENTERPRISE_OPERATIONS,
        task_id: str | None = None,
    ) -> DataAnalysisResult:
        task_id = task_id or f"analysis-{abs(hash(question))}"
        if self._trace_recorder:
            self._trace_recorder.start_task(task_id=task_id, user_input=question)

        trace = AnalysisTrace(workflow_name="enterprise_data_analysis")

        intent = self._nlu.parse(question, domain)
        trace = trace.add_success("intent.parse", domain=intent.domain.value)

        schema = await self._sql_agent.inspect_schema()
        trace = trace.add_success("schema.inspect", tables=[table.name for table in schema.tables])

        plan = AnalysisPlan(
            goal=question,
            steps=["intent.parse", "schema.inspect", "analysis.plan", "sql.generate", "sql.execute", "python.analyze", "chart.generate", "report.generate"],
        )
        trace = trace.add_success(
            "analysis.plan",
            steps=plan.steps,
        )
        if self._trace_recorder:
            self._trace_recorder.record_plan(task_id=task_id, plan={"goal": plan.goal, "steps": plan.steps})

        sql_plan = self._sql_agent.generate_sql(intent=intent, schema=schema)
        trace = trace.add_success("sql.generate", sql=sql_plan.sql)

        started = perf_counter()
        sql_result = await self._sql_agent.execute(sql_plan)
        sql_latency_ms = int((perf_counter() - started) * 1000)
        trace = trace.add_success("sql.execute", row_count=len(sql_result.query_result.frame))
        if self._trace_recorder:
            self._trace_recorder.record_tool_call(
                task_id=task_id,
                tool_name="sql_tool",
                parameters={"sql": sql_plan.sql},
                result={"row_count": len(sql_result.query_result.frame)},
                latency_ms=sql_latency_ms,
            )

        started = perf_counter()
        analysis = await self._python_tool.analyze(sql_result.query_result.frame)
        analysis_latency_ms = int((perf_counter() - started) * 1000)
        trace = trace.add_success(
            "python.analyze",
            trend=analysis.trend.direction,
            anomaly_count=len(analysis.anomalies),
        )
        if self._trace_recorder:
            self._trace_recorder.record_tool_call(
                task_id=task_id,
                tool_name="python_analysis_tool",
                parameters={"row_count": len(sql_result.query_result.frame)},
                result={
                    "trend": analysis.trend.direction,
                    "change_rate": analysis.trend.change_rate,
                    "anomaly_count": len(analysis.anomalies),
                },
                latency_ms=analysis_latency_ms,
            )

        started = perf_counter()
        chart = await self._chart_tool.generate(sql_result.query_result.frame, metric_column=sql_plan.metric_column)
        chart_latency_ms = int((perf_counter() - started) * 1000)
        trace = trace.add_success("chart.generate", kind=chart.kind)
        if self._trace_recorder:
            self._trace_recorder.record_tool_call(
                task_id=task_id,
                tool_name="chart_tool",
                parameters={"metric_column": sql_plan.metric_column},
                result={"kind": chart.kind, "title": chart.title},
                latency_ms=chart_latency_ms,
            )

        started = perf_counter()
        report = await self._report_agent.generate(
            question=question,
            domain=intent.domain,
            sql_plan=sql_plan,
            analysis=analysis,
            chart=chart,
        )
        report_latency_ms = int((perf_counter() - started) * 1000)
        trace = trace.add_success("report.generate", title=report.title)
        if self._trace_recorder:
            self._trace_recorder.record_tool_call(
                task_id=task_id,
                tool_name="report_agent",
                parameters={"question": question, "domain": intent.domain.value},
                result={"title": report.title, "section_count": len(report.sections)},
                latency_ms=report_latency_ms,
            )

        return DataAnalysisResult(
            domain=intent.domain,
            plan=plan,
            sql=sql_plan.sql,
            sql_plan=sql_plan,
            row_count=len(sql_result.query_result.frame),
            analysis=analysis,
            chart=chart,
            report=report,
            trace=trace,
        )
