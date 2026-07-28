import unittest

from app.data_analysis.trace import AnalysisTrace
from app.evaluation.evaluator import AgentEvaluator, EvaluationCase
from app.evaluation.loader import EvaluationCaseLoader
from app.evaluation.metrics import MetricName


class EvaluationSystemTests(unittest.TestCase):
    def test_evaluates_successful_agent_trace(self) -> None:
        trace = (
            AnalysisTrace(workflow_name="enterprise_data_analysis")
            .add_success("intent.parse")
            .add_success("schema.inspect")
            .add_success("sql.generate", sql="SELECT date, revenue FROM sales_daily")
            .add_success("sql.execute", row_count=4)
            .add_success("python.analyze")
            .add_success("chart.generate")
            .add_success("report.generate")
        )
        case = EvaluationCase(
            id="case-1",
            question="Analyze revenue trend",
            expected_sql_contains=["select", "sales_daily", "revenue"],
            expected_tool_sequence=[
                "sql.generate",
                "sql.execute",
                "python.analyze",
                "chart.generate",
                "report.generate",
            ],
            expected_answer_terms=["trend", "revenue"],
        )

        result = AgentEvaluator().evaluate_trace(
            trace=trace,
            case=case,
            answer="Revenue trend is down based on real query results.",
        )

        self.assertEqual(result.case_id, "case-1")
        self.assertEqual(result.score(MetricName.TASK_SUCCESS_RATE), 1.0)
        self.assertEqual(result.score(MetricName.SQL_ACCURACY), 1.0)
        self.assertEqual(result.score(MetricName.TOOL_CALLING_ACCURACY), 1.0)
        self.assertEqual(result.score(MetricName.ANSWER_QUALITY), 1.0)
        self.assertEqual(result.overall_score, 1.0)

    def test_penalizes_failed_trace_and_missing_tools(self) -> None:
        trace = AnalysisTrace(workflow_name="enterprise_data_analysis").add_success("intent.parse")
        case = EvaluationCase(
            id="case-2",
            question="Analyze revenue trend",
            expected_sql_contains=["sales_daily"],
            expected_tool_sequence=["sql.generate", "sql.execute"],
            expected_answer_terms=["revenue"],
        )

        result = AgentEvaluator().evaluate_trace(trace=trace, case=case, answer="No useful answer")

        self.assertEqual(result.score(MetricName.TASK_SUCCESS_RATE), 0.0)
        self.assertEqual(result.score(MetricName.SQL_ACCURACY), 0.0)
        self.assertEqual(result.score(MetricName.TOOL_CALLING_ACCURACY), 0.0)
        self.assertEqual(result.score(MetricName.ANSWER_QUALITY), 0.0)

    def test_loads_yaml_test_cases(self) -> None:
        cases = EvaluationCaseLoader.from_directory("app/evaluation/test_cases").load()

        self.assertTrue(cases)
        self.assertEqual(cases[0].id, "enterprise_sales_decline")
        self.assertIn("sales_daily", cases[0].expected_sql_contains)


if __name__ == "__main__":
    unittest.main()
