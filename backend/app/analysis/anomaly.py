from __future__ import annotations

from typing import Any

from app.analysis.base import AnalysisSkill, AnalysisSkillInput, AnalysisSkillResult, numeric_series, require_non_empty_frame


class AnomalyAnalysisSkill(AnalysisSkill):
    name = "anomaly"

    def run(self, skill_input: AnalysisSkillInput) -> AnalysisSkillResult:
        require_non_empty_frame(skill_input.frame)
        values = numeric_series(skill_input.frame, skill_input.metric_column)
        median = float(values.median())
        absolute_deviation = (values - median).abs()
        mad = float(absolute_deviation.median())
        threshold = max(mad * 3, 1e-9)

        anomalies: list[dict[str, Any]] = []
        for index, value in values.items():
            metric_value = float(value)
            if abs(metric_value - median) > threshold:
                item: dict[str, Any] = {
                    "metric": metric_value,
                    "distance_from_median": round(abs(metric_value - median), 6),
                }
                if skill_input.time_column and skill_input.time_column in skill_input.frame.columns:
                    item[skill_input.time_column] = str(skill_input.frame.loc[index, skill_input.time_column])
                anomalies.append(item)

        return AnalysisSkillResult(
            skill_name=self.name,
            summary={
                "anomaly_count": len(anomalies),
                "median": median,
                "threshold": threshold,
            },
            evidence={"anomalies": anomalies},
        )
