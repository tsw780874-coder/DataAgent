import pandas as pd
import pytest

from app.analysis import (
    AnalysisSkillEngine,
    AnalysisSkillInput,
    AnomalyAnalysisSkill,
    ComparisonAnalysisSkill,
    ForecastAnalysisSkill,
    RootCauseAnalysisSkill,
    SentimentAnalysisSkill,
    TrendAnalysisSkill,
)


def test_trend_skill_computes_direction_and_change_rate_from_real_frame() -> None:
    frame = pd.DataFrame(
        {
            "date": ["2026-01-01", "2026-01-02", "2026-01-03"],
            "revenue": [100.0, 120.0, 150.0],
        }
    )

    result = TrendAnalysisSkill().run(AnalysisSkillInput(frame=frame, metric_column="revenue", time_column="date"))

    assert result.skill_name == "trend"
    assert result.summary["direction"] == "up"
    assert result.summary["change_rate"] == 0.5
    assert result.evidence["first_value"] == 100.0
    assert result.evidence["last_value"] == 150.0


def test_comparison_skill_compares_metric_by_dimension() -> None:
    frame = pd.DataFrame(
        {
            "region": ["north", "north", "south"],
            "revenue": [100.0, 50.0, 80.0],
        }
    )

    result = ComparisonAnalysisSkill().run(
        AnalysisSkillInput(frame=frame, metric_column="revenue", dimension_column="region")
    )

    assert result.skill_name == "comparison"
    assert result.summary["top_group"] == "north"
    assert result.summary["bottom_group"] == "south"
    assert result.evidence["groups"]["north"] == 150.0


def test_root_cause_skill_ranks_dimension_contributors_to_metric_change() -> None:
    frame = pd.DataFrame(
        {
            "period": ["before", "before", "after", "after"],
            "channel": ["organic", "paid", "organic", "paid"],
            "revenue": [100.0, 100.0, 80.0, 40.0],
        }
    )

    result = RootCauseAnalysisSkill().run(
        AnalysisSkillInput(
            frame=frame,
            metric_column="revenue",
            time_column="period",
            dimension_column="channel",
        )
    )

    assert result.skill_name == "root_cause"
    assert result.summary["overall_delta"] == -80.0
    assert result.evidence["contributors"][0]["dimension"] == "paid"
    assert result.evidence["contributors"][0]["delta"] == -60.0


def test_forecast_skill_projects_next_value_with_linear_trend() -> None:
    frame = pd.DataFrame({"day": [1, 2, 3, 4], "orders": [10, 12, 14, 16]})

    result = ForecastAnalysisSkill().run(AnalysisSkillInput(frame=frame, metric_column="orders", time_column="day"))

    assert result.skill_name == "forecast"
    assert result.summary["next_value"] == 18.0
    assert result.summary["method"] == "linear_trend"


def test_sentiment_skill_summarizes_score_distribution() -> None:
    frame = pd.DataFrame({"sentiment": [0.8, 0.2, -0.6, 0.0]})

    result = SentimentAnalysisSkill().run(AnalysisSkillInput(frame=frame, metric_column="sentiment"))

    assert result.skill_name == "sentiment"
    assert result.summary["label"] == "positive"
    assert result.evidence["positive_count"] == 2
    assert result.evidence["negative_count"] == 1


def test_anomaly_skill_detects_outliers_without_generating_fake_data() -> None:
    frame = pd.DataFrame({"date": ["d1", "d2", "d3", "d4"], "metric": [10.0, 11.0, 200.0, 12.0]})

    result = AnomalyAnalysisSkill().run(AnalysisSkillInput(frame=frame, metric_column="metric", time_column="date"))

    assert result.skill_name == "anomaly"
    assert result.summary["anomaly_count"] == 1
    assert result.evidence["anomalies"][0]["date"] == "d3"


def test_analysis_skill_engine_runs_selected_reusable_skills() -> None:
    frame = pd.DataFrame({"date": ["d1", "d2", "d3"], "metric": [10.0, 20.0, 30.0]})
    engine = AnalysisSkillEngine.with_default_skills()

    results = engine.run(["trend", "forecast"], AnalysisSkillInput(frame=frame, metric_column="metric", time_column="date"))

    assert [result.skill_name for result in results] == ["trend", "forecast"]


def test_analysis_skill_engine_rejects_unknown_skill() -> None:
    engine = AnalysisSkillEngine.with_default_skills()

    with pytest.raises(KeyError, match="Analysis skill is not registered"):
        engine.get_skill("unknown")
