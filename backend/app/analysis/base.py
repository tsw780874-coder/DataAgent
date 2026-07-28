from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class AnalysisSkillInput:
    frame: pd.DataFrame
    metric_column: str
    time_column: str | None = None
    dimension_column: str | None = None
    context: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class AnalysisSkillResult:
    skill_name: str
    summary: dict[str, Any]
    evidence: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


class AnalysisSkill(ABC):
    name: str

    @abstractmethod
    def run(self, skill_input: AnalysisSkillInput) -> AnalysisSkillResult:
        raise NotImplementedError


def require_non_empty_frame(frame: pd.DataFrame) -> None:
    if frame.empty:
        raise ValueError("Analysis requires a non-empty real data frame")


def numeric_series(frame: pd.DataFrame, column: str) -> pd.Series:
    if column not in frame.columns:
        raise ValueError(f"Metric column does not exist: {column}")
    series = pd.to_numeric(frame[column], errors="coerce").dropna()
    if series.empty:
        raise ValueError(f"Metric column contains no numeric values: {column}")
    return series
