from __future__ import annotations

from app.analysis.anomaly import AnomalyAnalysisSkill
from app.analysis.base import AnalysisSkill, AnalysisSkillInput, AnalysisSkillResult
from app.analysis.comparison import ComparisonAnalysisSkill
from app.analysis.forecast import ForecastAnalysisSkill
from app.analysis.root_cause import RootCauseAnalysisSkill
from app.analysis.sentiment import SentimentAnalysisSkill
from app.analysis.trend import TrendAnalysisSkill


class AnalysisSkillEngine:
    def __init__(self, skills: list[AnalysisSkill]) -> None:
        self._skills: dict[str, AnalysisSkill] = {}
        for skill in skills:
            self.register(skill)

    @classmethod
    def with_default_skills(cls) -> "AnalysisSkillEngine":
        return cls(
            [
                TrendAnalysisSkill(),
                ComparisonAnalysisSkill(),
                RootCauseAnalysisSkill(),
                ForecastAnalysisSkill(),
                SentimentAnalysisSkill(),
                AnomalyAnalysisSkill(),
            ]
        )

    def register(self, skill: AnalysisSkill) -> None:
        if skill.name in self._skills:
            raise ValueError(f"Analysis skill already registered: {skill.name}")
        self._skills[skill.name] = skill

    def get_skill(self, name: str) -> AnalysisSkill:
        try:
            return self._skills[name]
        except KeyError as exc:
            raise KeyError(f"Analysis skill is not registered: {name}") from exc

    def list_skill_names(self) -> list[str]:
        return sorted(self._skills)

    def run(self, skill_names: list[str], skill_input: AnalysisSkillInput) -> list[AnalysisSkillResult]:
        return [self.get_skill(name).run(skill_input) for name in skill_names]
