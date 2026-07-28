import unittest

from app.agents.analyst_agent import AnalystAgent
from app.agents.report_agent import ReportAgent
from app.agents.sql_agent import SQLAgent
from app.core.config import BACKEND_ROOT
from app.data_analysis.datasource import SQLiteDataSource
from app.data_analysis.domains import DataDomain
from app.observability.trace import AgentTraceRecorder, InMemoryTraceStore
from app.semantic import SemanticLayer
from app.tools.chart_tool import ChartTool
from app.tools.python_analysis_tool import PythonAnalysisTool
from app.tools.sql_tool import SQLTool
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path


class ObservabilityTraceTests(unittest.TestCase):
    def test_records_complete_agent_trace(self) -> None:
        store = InMemoryTraceStore()
        recorder = AgentTraceRecorder(store=store)

        recorder.start_task(task_id="task-1", user_input="Analyze sales decline")
        recorder.record_plan(task_id="task-1", plan={"steps": ["sql.generate", "sql.execute"]})
        recorder.record_model_call(
            task_id="task-1",
            model="deepseek-v4-pro",
            parameters={"temperature": 0.2},
            result={"content": "plan"},
            input_tokens=12,
            output_tokens=8,
            latency_ms=21,
        )
        recorder.record_tool_call(
            task_id="task-1",
            tool_name="sql_tool",
            parameters={"sql": "SELECT revenue FROM sales_daily"},
            result={"row_count": 4},
            latency_ms=13,
        )

        trace = store.get("task-1")

        self.assertEqual(trace.task_id, "task-1")
        self.assertEqual(trace.user_input, "Analyze sales decline")
        self.assertEqual(trace.plan["steps"], ["sql.generate", "sql.execute"])
        self.assertEqual(trace.model_calls[0].token_usage["total_tokens"], 20)
        self.assertEqual(trace.tool_calls[0].tool_name, "sql_tool")
        self.assertGreaterEqual(trace.duration_ms, 0)

    def test_analyst_agent_records_trace_when_recorder_is_provided(self) -> None:
        async def run_case() -> None:
            with tempfile.TemporaryDirectory() as temp_dir:
                db_path = Path(temp_dir) / "ops.db"
                with closing(sqlite3.connect(db_path)) as conn:
                    conn.execute("CREATE TABLE sales_daily (date TEXT NOT NULL, revenue REAL NOT NULL, orders INTEGER NOT NULL)")
                    conn.executemany(
                        "INSERT INTO sales_daily(date, revenue, orders) VALUES (?, ?, ?)",
                        [("2026-01-01", 10.0, 1), ("2026-01-02", 8.0, 1)],
                    )
                    conn.commit()
                datasource = SQLiteDataSource(database_path=str(db_path))
                store = InMemoryTraceStore()
                analyst = AnalystAgent(
                    sql_agent=SQLAgent(
                        sql_tool=SQLTool(datasource=datasource),
                        semantic_layer=SemanticLayer.from_directory(str(BACKEND_ROOT / "app" / "semantic")),
                    ),
                    python_tool=PythonAnalysisTool(),
                    chart_tool=ChartTool(),
                    report_agent=ReportAgent(),
                    trace_recorder=AgentTraceRecorder(store=store),
                )

                await analyst.analyze(
                    question="Analyze sales decline",
                    datasource=datasource,
                    domain=DataDomain.ENTERPRISE_OPERATIONS,
                    task_id="task-agent",
                )

                trace = store.get("task-agent")
                self.assertEqual(trace.user_input, "Analyze sales decline")
                self.assertTrue(trace.plan)
                self.assertEqual(trace.tool_calls[0].tool_name, "sql_tool")

        import asyncio

        asyncio.run(run_case())


if __name__ == "__main__":
    unittest.main()
