from dataclasses import dataclass, field

from app.data_analysis.trace import AnalysisTrace, TraceStep
from app.evaluation.metrics import MetricName, MetricScore, clamp_score


@dataclass(frozen=True)
class EvaluationCase:
    id: str
    question: str
    expected_sql_contains: list[str] = field(default_factory=list)
    expected_tool_sequence: list[str] = field(default_factory=list)
    expected_answer_terms: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class EvaluationResult:
    case_id: str
    metrics: list[MetricScore]

    def score(self, name: MetricName) -> float:
        for metric in self.metrics:
            if metric.name == name:
                return metric.score
        raise KeyError(name)

    @property
    def overall_score(self) -> float:
        if not self.metrics:
            return 0.0
        return clamp_score(sum(metric.score for metric in self.metrics) / len(self.metrics))


class AgentEvaluator:
    def evaluate(
        self,
        *,
        question: str = "",
        sql: str = "",
        tool_calls: list[str] | None = None,
        answer: str = "",
        expected_sql_contains: list[str] | None = None,
        expected_tool_sequence: list[str] | None = None,
        expected_answer_terms: list[str] | None = None,
    ) -> EvaluationResult:
        """Evaluate without requiring a full AnalysisTrace."""
        case = EvaluationCase(
            id=f"eval_{hash(question) & 0x7FFFFFFF:08x}",
            question=question,
            expected_sql_contains=expected_sql_contains or [],
            expected_tool_sequence=expected_tool_sequence or [],
            expected_answer_terms=expected_answer_terms or [],
        )
        # Build a minimal trace from inputs
        steps: list[TraceStep] = []
        if sql:
            steps.append(TraceStep(name="sql.generate", status="success", metadata={"sql": sql}))
        for tc in (tool_calls or []):
            steps.append(TraceStep(name=tc, status="success", metadata={}))
        if answer:
            steps.append(TraceStep(name="report.generate", status="success", metadata={"answer": answer}))
        trace = AnalysisTrace(workflow_name="evaluation", steps=steps)
        return self.evaluate_trace(trace=trace, case=case, answer=answer)

    def evaluate_trace(self, *, trace: AnalysisTrace, case: EvaluationCase, answer: str) -> EvaluationResult:
        return EvaluationResult(
            case_id=case.id,
            metrics=[
                self._task_success_rate(trace),
                self._sql_accuracy(trace, case),
                self._tool_calling_accuracy(trace, case),
                self._answer_quality(answer, case),
            ],
        )

    def _task_success_rate(self, trace: AnalysisTrace) -> MetricScore:
        failed = any(step.status != "success" for step in trace.steps)
        has_report = any(step.name == "report.generate" and step.status == "success" for step in trace.steps)
        score = 0.0 if failed or not has_report else 1.0
        reason = "report.generate completed successfully" if score == 1.0 else "trace did not complete report generation"
        return MetricScore(MetricName.TASK_SUCCESS_RATE, score, reason)

    def _sql_accuracy(self, trace: AnalysisTrace, case: EvaluationCase) -> MetricScore:
        sql_text = self._latest_sql(trace).lower()
        if not case.expected_sql_contains:
            return MetricScore(MetricName.SQL_ACCURACY, 1.0, "no SQL expectation configured")
        matches = sum(1 for expected in case.expected_sql_contains if expected.lower() in sql_text)
        score = clamp_score(matches / len(case.expected_sql_contains))
        return MetricScore(MetricName.SQL_ACCURACY, score, f"matched {matches}/{len(case.expected_sql_contains)} SQL expectations")

    def _tool_calling_accuracy(self, trace: AnalysisTrace, case: EvaluationCase) -> MetricScore:
        actual = [step.name for step in trace.steps]
        if not case.expected_tool_sequence:
            return MetricScore(MetricName.TOOL_CALLING_ACCURACY, 1.0, "no tool sequence expectation configured")
        cursor = 0
        for tool_name in case.expected_tool_sequence:
            try:
                index = actual.index(tool_name, cursor)
            except ValueError:
                break
            cursor = index + 1
        matched = cursor if cursor <= len(case.expected_tool_sequence) else len(case.expected_tool_sequence)
        # cursor is an index in actual, not match count; compute directly for clarity.
        matched = self._ordered_match_count(actual, case.expected_tool_sequence)
        score = clamp_score(matched / len(case.expected_tool_sequence))
        return MetricScore(
            MetricName.TOOL_CALLING_ACCURACY,
            score,
            f"matched {matched}/{len(case.expected_tool_sequence)} expected tool calls in order",
        )

    def _answer_quality(self, answer: str, case: EvaluationCase) -> MetricScore:
        normalized = answer.lower()
        if not case.expected_answer_terms:
            return MetricScore(MetricName.ANSWER_QUALITY, 1.0, "no answer expectation configured")
        matches = sum(1 for term in case.expected_answer_terms if term.lower() in normalized)
        score = clamp_score(matches / len(case.expected_answer_terms))
        return MetricScore(MetricName.ANSWER_QUALITY, score, f"matched {matches}/{len(case.expected_answer_terms)} answer terms")

    def _latest_sql(self, trace: AnalysisTrace) -> str:
        for step in reversed(trace.steps):
            sql = step.metadata.get("sql")
            if isinstance(sql, str):
                return sql
        return ""

    def _ordered_match_count(self, actual: list[str], expected: list[str]) -> int:
        count = 0
        start = 0
        for expected_name in expected:
            try:
                index = actual.index(expected_name, start)
            except ValueError:
                break
            count += 1
            start = index + 1
        return count
