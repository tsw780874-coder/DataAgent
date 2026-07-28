from pathlib import Path

import yaml

from app.evaluation.evaluator import EvaluationCase


class EvaluationCaseLoader:
    def __init__(self, *, directory: str) -> None:
        self._directory = Path(directory)

    @classmethod
    def from_directory(cls, directory: str) -> "EvaluationCaseLoader":
        return cls(directory=directory)

    def load(self) -> list[EvaluationCase]:
        cases = []
        for path in sorted(self._directory.glob("*.yaml")):
            with path.open("r", encoding="utf-8") as handle:
                payload = yaml.safe_load(handle) or {}
            cases.append(
                EvaluationCase(
                    id=payload["id"],
                    question=payload["question"],
                    expected_sql_contains=list(payload.get("expected_sql_contains", [])),
                    expected_tool_sequence=list(payload.get("expected_tool_sequence", [])),
                    expected_answer_terms=list(payload.get("expected_answer_terms", [])),
                )
            )
        return cases
