import pandas as pd

from app.data_analysis.charts import ChartSpec, ChartSpecGenerator


class ChartTool:
    def __init__(self, generator: ChartSpecGenerator | None = None) -> None:
        self._generator = generator or ChartSpecGenerator()

    async def generate(self, frame: pd.DataFrame, *, metric_column: str) -> ChartSpec:
        return self._generator.generate(frame, metric_column=metric_column)
