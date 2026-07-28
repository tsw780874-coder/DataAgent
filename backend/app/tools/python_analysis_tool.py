import pandas as pd

from app.data_analysis.analyzer import AnalysisSummary, PandasAnalyzer


class PythonAnalysisTool:
    def __init__(self, analyzer: PandasAnalyzer | None = None) -> None:
        self._analyzer = analyzer or PandasAnalyzer()

    async def analyze(self, frame: pd.DataFrame) -> AnalysisSummary:
        return self._analyzer.analyze(frame)
