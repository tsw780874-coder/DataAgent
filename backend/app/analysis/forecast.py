from __future__ import annotations

from app.analysis.base import AnalysisSkill, AnalysisSkillInput, AnalysisSkillResult, numeric_series, require_non_empty_frame


class ForecastAnalysisSkill(AnalysisSkill):
    name = "forecast"

    def run(self, skill_input: AnalysisSkillInput) -> AnalysisSkillResult:
        require_non_empty_frame(skill_input.frame)
        values = numeric_series(skill_input.frame, skill_input.metric_column).astype(float)
        if len(values) == 1:
            next_value = float(values.iloc[-1])
            slope = 0.0
        else:
            slope = float((values.iloc[-1] - values.iloc[0]) / (len(values) - 1))
            next_value = round(float(values.iloc[-1] + slope), 6)

        return AnalysisSkillResult(
            skill_name=self.name,
            summary={
                "method": "linear_trend",
                "next_value": next_value,
            },
            evidence={
                "last_value": float(values.iloc[-1]),
                "slope": round(slope, 6),
                "points": int(len(values)),
            },
            warnings=["Forecast is a simple statistical projection, not a causal prediction"],
        )
