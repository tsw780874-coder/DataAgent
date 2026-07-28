from __future__ import annotations

from app.analysis.base import AnalysisSkill, AnalysisSkillInput, AnalysisSkillResult, numeric_series, require_non_empty_frame


class ComparisonAnalysisSkill(AnalysisSkill):
    name = "comparison"

    def run(self, skill_input: AnalysisSkillInput) -> AnalysisSkillResult:
        require_non_empty_frame(skill_input.frame)
        if not skill_input.dimension_column:
            raise ValueError("Comparison analysis requires dimension_column")
        if skill_input.dimension_column not in skill_input.frame.columns:
            raise ValueError(f"Dimension column does not exist: {skill_input.dimension_column}")

        values = numeric_series(skill_input.frame, skill_input.metric_column)
        grouped = (
            skill_input.frame.loc[values.index]
            .assign(_metric=values)
            .groupby(skill_input.dimension_column)["_metric"]
            .sum()
            .sort_values(ascending=False)
        )
        groups = {str(key): float(value) for key, value in grouped.items()}
        top_group = str(grouped.index[0])
        bottom_group = str(grouped.index[-1])

        return AnalysisSkillResult(
            skill_name=self.name,
            summary={
                "top_group": top_group,
                "bottom_group": bottom_group,
                "group_count": int(len(grouped)),
            },
            evidence={"groups": groups},
        )
