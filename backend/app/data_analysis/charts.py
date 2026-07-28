from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class ChartSpec:
    kind: str
    x: str | None
    y: str
    title: str
    data: list[dict[str, Any]] = field(default_factory=list)


class ChartSpecGenerator:
    def generate(self, frame: pd.DataFrame, *, metric_column: str) -> ChartSpec:
        has_date = "date" in frame.columns
        kind = "line" if has_date else "bar"
        x = "date" if has_date else None
        return ChartSpec(
            kind=kind,
            x=x,
            y="metric",
            title=f"{metric_column} 趋势图" if has_date else f"{metric_column} 分布图",
            data=frame.to_dict(orient="records"),
        )
