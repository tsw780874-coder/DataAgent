from dataclasses import dataclass
from typing import Any

import httpx

from app.models.gateway import ModelRequest, ModelResponse
from app.models.provider import ModelProvider, ModelProviderError


@dataclass(frozen=True)
class OpenAICompatibleProviderConfig:
    name: str
    base_url: str
    api_key: str
    supported_models: set[str]
    model_aliases: dict[str, str] | None = None
    timeout_seconds: float = 30


class OpenAICompatibleProvider(ModelProvider):
    def __init__(self, config: OpenAICompatibleProviderConfig) -> None:
        self._config = config

    @property
    def name(self) -> str:
        return self._config.name

    def supports(self, model: str) -> bool:
        return model in self._config.supported_models

    def api_model_for(self, model: str) -> str:
        aliases = self._config.model_aliases or {}
        return aliases.get(model, model)

    async def complete(self, request: ModelRequest) -> ModelResponse:
        if not request.model:
            raise ModelProviderError("request.model is required")
        if not self._config.api_key:
            raise ModelProviderError(f"{self.name} API key is not configured")

        payload: dict[str, Any] = {
            "model": self.api_model_for(request.model),
            "messages": request.messages,
            "temperature": request.temperature,
            "top_p": request.top_p,
        }
        timeout = request.timeout_seconds or self._config.timeout_seconds

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self._config.base_url.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self._config.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ModelProviderError(str(exc)) from exc

        data = response.json()
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ModelProviderError("provider response did not contain chat content") from exc

        usage = data.get("usage") or {}
        return ModelResponse(content=content, model=request.model, usage=usage)
