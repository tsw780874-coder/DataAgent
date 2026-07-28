from dataclasses import dataclass, field
from enum import StrEnum


class ModelTaskType(StrEnum):
    SIMPLE = "simple"
    NORMAL_ANALYSIS = "normal_analysis"
    COMPLEX_REASONING = "complex_reasoning"


@dataclass(frozen=True)
class ModelRoute:
    primary_model: str
    fallback_models: list[str] = field(default_factory=list)

    @property
    def candidates(self) -> list[str]:
        return [self.primary_model, *self.fallback_models]


class ModelRouter:
    def __init__(self, routes: dict[ModelTaskType, ModelRoute] | None = None) -> None:
        self._routes = routes or {
            ModelTaskType.SIMPLE: ModelRoute(
                primary_model="glm-4.7-flash",
                fallback_models=["qwen3.6-flash", "groq", "deepseek-v4-flash"],
            ),
            ModelTaskType.NORMAL_ANALYSIS: ModelRoute(
                primary_model="deepseek-v4-flash",
                fallback_models=["glm-4.7-flash", "qwen3.6-flash", "groq"],
            ),
            ModelTaskType.COMPLEX_REASONING: ModelRoute(
                primary_model="deepseek-v4-pro",
                fallback_models=["deepseek-v4-flash", "glm-4.7-flash", "qwen3.6-flash"],
            ),
        }

    def select_route(self, task_type: ModelTaskType) -> ModelRoute:
        return self._routes[task_type]

    @property
    def routes(self) -> dict[ModelTaskType, ModelRoute]:
        return dict(self._routes)
