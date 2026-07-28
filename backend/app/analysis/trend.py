from __future__ import annotations

from app.analysis.base import AnalysisSkill, AnalysisSkillInput, AnalysisSkillResult, numeric_series, require_non_empty_frame


class TrendAnalysisSkill(AnalysisSkill):
    name = "trend"

    def run(self, skill_input: AnalysisSkillInput) -> AnalysisSkillResult:
        require_non_empty_frame(skill_input.frame)
        values = numeric_series(skill_input.frame, skill_input.metric_column)

        first_value = float(values.iloc[0])
        last_value = float(values.iloc[-1])
        change_rate = 0.0 if first_value == 0 else round((last_value - first_value) / abs(first_value), 6)
        direction = "up" if change_rate > 0 else "down" if change_rate < 0 else "flat"

        return AnalysisSkillResult(
            skill_name=self.name,
            summary={
                "direction": direction,
                "change_rate": change_rate,
            },
            evidence={
                "first_value": first_value,
                "last_value": last_value,
                "row_count": int(len(values)),
            },
        )
