from dataclasses import dataclass, field


@dataclass(frozen=True)
class AnalysisPlan:
    goal: str
    steps: list[str] = field(default_factory=list)
