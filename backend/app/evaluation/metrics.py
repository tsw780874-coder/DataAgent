from dataclasses import dataclass
from enum import StrEnum


class MetricName(StrEnum):
    TASK_SUCCESS_RATE = "task_success_rate"
    SQL_ACCURACY = "sql_accuracy"
    TOOL_CALLING_ACCURACY = "tool_calling_accuracy"
    ANSWER_QUALITY = "answer_quality"


@dataclass(frozen=True)
class MetricScore:
    name: MetricName
    score: float
    reason: str


def clamp_score(value: float) -> float:
    return max(0.0, min(1.0, round(value, 6)))
