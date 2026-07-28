from __future__ import annotations

from app.analysis.base import AnalysisSkill, AnalysisSkillInput, AnalysisSkillResult, numeric_series, require_non_empty_frame


class SentimentAnalysisSkill(AnalysisSkill):
    name = "sentiment"

    def run(self, skill_input: AnalysisSkillInput) -> AnalysisSkillResult:
        require_non_empty_frame(skill_input.frame)
        values = numeric_series(skill_input.frame, skill_input.metric_column)
        average_score = round(float(values.mean()), 6)
        positive_count = int((values > 0).sum())
        negative_count = int((values < 0).sum())
        neutral_count = int((values == 0).sum())
        label = "positive" if average_score > 0 else "negative" if average_score < 0 else "neutral"

        return AnalysisSkillResult(
            skill_name=self.name,
            summary={
                "label": label,
                "average_score": average_score,
            },
            evidence={
                "positive_count": positive_count,
                "negative_count": negative_count,
                "neutral_count": neutral_count,
                "row_count": int(len(values)),
            },
        )
