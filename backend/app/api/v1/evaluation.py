"""Evaluation API — submit tasks and retrieve scored results."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.api.v1.auth import get_current_user
from app.auth.schemas import UserRead
from app.evaluation import AgentEvaluator, EvaluationCaseLoader, MetricName

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


class EvaluationRunRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    expected_sql_contains: list[str] = Field(default_factory=list)
    expected_tool_sequence: list[str] = Field(default_factory=list)
    expected_answer_terms: list[str] = Field(default_factory=list)
    sql: str | None = None
    tool_calls: list[str] = Field(default_factory=list)
    answer: str | None = None


class MetricScoreResponse(BaseModel):
    name: str
    score: float
    reason: str


class EvaluationRunResponse(BaseModel):
    case_id: str
    metrics: list[MetricScoreResponse]
    overall_score: float


@router.post("/runs", response_model=EvaluationRunResponse)
def run_evaluation(
    request: EvaluationRunRequest,
    current_user: UserRead = Depends(get_current_user),
) -> EvaluationRunResponse:
    """Submit an evaluation case and get scored results."""
    evaluator = AgentEvaluator()
    result = evaluator.evaluate(
        question=request.question,
        sql=request.sql or "",
        tool_calls=request.tool_calls,
        answer=request.answer or "",
        expected_sql_contains=request.expected_sql_contains,
        expected_tool_sequence=request.expected_tool_sequence,
        expected_answer_terms=request.expected_answer_terms,
    )
    return EvaluationRunResponse(
        case_id=result.case_id,
        metrics=[
            MetricScoreResponse(name=m.name.value, score=m.score, reason=m.reason)
            for m in result.metrics
        ],
        overall_score=result.overall_score,
    )


@router.get("/test-cases")
def list_test_cases(
    current_user: UserRead = Depends(get_current_user),
) -> list[dict]:
    """List built-in evaluation test cases."""
    from pathlib import Path
    loader = EvaluationCaseLoader(directory=Path("app/evaluation/test_cases"))
    cases = loader.load()
    return [
        {
            "id": c.id,
            "question": c.question,
            "expected_sql_contains": c.expected_sql_contains,
            "expected_tool_sequence": c.expected_tool_sequence,
            "expected_answer_terms": c.expected_answer_terms,
        }
        for c in cases
    ]


@router.get("/metrics")
def list_metrics(
    current_user: UserRead = Depends(get_current_user),
) -> list[dict]:
    """List available evaluation metrics."""
    return [
        {"name": m.value, "description": _metric_description(m)}
        for m in MetricName
    ]


def _metric_description(m: MetricName) -> str:
    return {
        MetricName.TASK_SUCCESS_RATE: "任务是否完成了所有步骤并生成报告",
        MetricName.SQL_ACCURACY: "生成的 SQL 是否包含预期的关键元素",
        MetricName.TOOL_CALLING_ACCURACY: "工具调用序列是否符合预期",
        MetricName.ANSWER_QUALITY: "最终回答是否覆盖了期望的关键信息",
    }.get(m, "")
