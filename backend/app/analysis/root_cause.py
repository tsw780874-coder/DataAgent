from __future__ import annotations

from app.analysis.base import AnalysisSkill, AnalysisSkillInput, AnalysisSkillResult, numeric_series, require_non_empty_frame


class RootCauseAnalysisSkill(AnalysisSkill):
    name = "root_cause"

    def run(self, skill_input: AnalysisSkillInput) -> AnalysisSkillResult:
        require_non_empty_frame(skill_input.frame)
        if not skill_input.time_column:
            raise ValueError("Root cause analysis requires time_column")
        if not skill_input.dimension_column:
            raise ValueError("Root cause analysis requires dimension_column")
        if skill_input.time_column not in skill_input.frame.columns:
            raise ValueError(f"Time column does not exist: {skill_input.time_column}")
        if skill_input.dimension_column not in skill_input.frame.columns:
            raise ValueError(f"Dimension column does not exist: {skill_input.dimension_column}")

        values = numeric_series(skill_input.frame, skill_input.metric_column)
        frame = skill_input.frame.loc[values.index].assign(_metric=values)
        ordered_periods = list(dict.fromkeys(frame[skill_input.time_column].astype(str).tolist()))
        if len(ordered_periods) < 2:
            raise ValueError("Root cause analysis requires at least two periods")

        first_period = ordered_periods[0]
        last_period = ordered_periods[-1]
        pivot = frame.pivot_table(
            index=skill_input.dimension_column,
            columns=skill_input.time_column,
            values="_metric",
            aggfunc="sum",
            fill_value=0.0,
        )
        contributors = []
        for dimension, row in pivot.iterrows():
            delta = float(row.get(last_period, 0.0) - row.get(first_period, 0.0))
            contributors.append({"dimension": str(dimension), "delta": delta})
        contributors.sort(key=lambda item: abs(item["delta"]), reverse=True)
        overall_delta = round(sum(item["delta"] for item in contributors), 6)

        return AnalysisSkillResult(
            skill_name=self.name,
            summary={
                "overall_delta": overall_delta,
                "first_period": first_period,
                "last_period": last_period,
            },
            evidence={"contributors": contributors},
        )
