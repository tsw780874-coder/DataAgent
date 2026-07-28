from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class TrendAnalysis:
    direction: str
    change_rate: float
    first_value: float
    last_value: float


@dataclass(frozen=True)
class AnalysisSummary:
    trend: TrendAnalysis
    anomalies: list[dict[str, Any]] = field(default_factory=list)
    row_count: int = 0


class PandasAnalyzer:
    def analyze(self, frame: pd.DataFrame) -> AnalysisSummary:
        if frame.empty:
            raise ValueError("Query returned no rows; analysis requires real data")

        metric_series = pd.to_numeric(frame["metric"], errors="coerce").dropna()
        if metric_series.empty:
            raise ValueError("Metric column contains no numeric values")

        first_value = float(metric_series.iloc[0])
        last_value = float(metric_series.iloc[-1])
        if first_value == 0:
            change_rate = 0.0
        else:
            change_rate = round((last_value - first_value) / abs(first_value), 6)
        direction = "up" if change_rate > 0 else "down" if change_rate < 0 else "flat"

        anomalies = self._detect_anomalies(frame)
        return AnalysisSummary(
            trend=TrendAnalysis(
                direction=direction,
                change_rate=change_rate,
                first_value=first_value,
                last_value=last_value,
            ),
            anomalies=anomalies,
            row_count=int(len(frame)),
        )

    def _detect_anomalies(self, frame: pd.DataFrame) -> list[dict[str, Any]]:
        values = pd.to_numeric(frame["metric"], errors="coerce")
        if len(values.dropna()) < 3:
            return []
        median = float(values.median())
        absolute_deviation = (values - median).abs()
        mad = float(absolute_deviation.median())
        threshold = max(mad * 3, 1e-9)
        anomalies: list[dict[str, Any]] = []
        for index, value in values.items():
            if abs(float(value) - median) > threshold:
                item: dict[str, Any] = {"metric": float(value)}
                if "date" in frame.columns:
                    item["date"] = str(frame.loc[index, "date"])
                anomalies.append(item)
        return anomalies
