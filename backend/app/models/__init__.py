"""Model gateway interfaces and routing primitives."""

from app.models.gateway import ModelGateway, ModelRequest, ModelResponse
from app.models.provider import ModelProvider, ModelProviderError
from app.models.router import ModelRoute, ModelRouter, ModelTaskType
from app.models.service import DefaultModelGateway, ModelGatewayError

__all__ = [
    "DefaultModelGateway",
    "ModelGateway",
    "ModelGatewayError",
    "ModelProvider",
    "ModelProviderError",
    "ModelRequest",
    "ModelResponse",
    "ModelRoute",
    "ModelRouter",
    "ModelTaskType",
]
