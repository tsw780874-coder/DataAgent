from abc import ABC, abstractmethod

from app.models.gateway import ModelRequest, ModelResponse


class ModelProviderError(RuntimeError):
    """Raised when a model provider cannot complete a request."""


class ModelProvider(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Stable provider name used for routing and telemetry."""

    @abstractmethod
    def supports(self, model: str) -> bool:
        """Return whether this provider can serve the requested model alias."""

    @abstractmethod
    async def complete(self, request: ModelRequest) -> ModelResponse:
        """Return a single completed model response."""
