from collections.abc import AsyncIterator
from dataclasses import replace
import asyncio

from app.models.accounting import estimate_cost_usd, estimate_input_tokens, estimate_tokens
from app.models.gateway import ModelGateway, ModelRequest, ModelResponse
from app.models.provider import ModelProvider, ModelProviderError
from app.models.router import ModelRouter


class ModelGatewayError(RuntimeError):
    """Raised when all model attempts fail."""


class DefaultModelGateway(ModelGateway):
    def __init__(
        self,
        *,
        providers: list[ModelProvider],
        router: ModelRouter | None = None,
        max_retries: int = 2,
        timeout_seconds: float = 30,
    ) -> None:
        self._providers = providers
        self._router = router or ModelRouter()
        self._max_retries = max(1, max_retries)
        self._timeout_seconds = timeout_seconds

    async def complete(self, request: ModelRequest) -> ModelResponse:
        candidate_models = [request.model] if request.model else self._router.select_route(request.task_type).candidates
        errors: list[str] = []
        first_model = candidate_models[0]

        for model in candidate_models:
            if not model:
                continue

            provider = self._find_provider(model)
            if provider is None:
                errors.append(f"{model}: no provider")
                continue

            model_request = replace(request, model=model)
            for attempt in range(1, self._max_retries + 1):
                try:
                    response = await asyncio.wait_for(
                        provider.complete(model_request),
                        timeout=request.timeout_seconds or self._timeout_seconds,
                    )
                    return self._with_accounting(
                        response=response,
                        request=model_request,
                        provider=provider,
                        attempt=attempt,
                        fallback_from=first_model if model != first_model else None,
                    )
                except TimeoutError:
                    errors.append(f"{model}: timeout on attempt {attempt}")
                    break
                except ModelProviderError as exc:
                    errors.append(f"{model}: {exc} on attempt {attempt}")

        raise ModelGatewayError("All model attempts failed: " + "; ".join(errors))

    async def stream(self, request: ModelRequest) -> AsyncIterator[str]:
        response = await self.complete(request)
        yield response.content

    def _find_provider(self, model: str) -> ModelProvider | None:
        for provider in self._providers:
            if provider.supports(model):
                return provider
        return None

    def _with_accounting(
        self,
        *,
        response: ModelResponse,
        request: ModelRequest,
        provider: ModelProvider,
        attempt: int,
        fallback_from: str | None,
    ) -> ModelResponse:
        input_tokens = int(
            response.usage.get("input_tokens")
            or response.usage.get("prompt_tokens")
            or estimate_input_tokens(request.messages)
        )
        output_tokens = int(
            response.usage.get("output_tokens")
            or response.usage.get("completion_tokens")
            or estimate_tokens(response.content)
        )
        usage = {
            **response.usage,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "cost_usd": estimate_cost_usd(response.model, input_tokens, output_tokens),
            "provider": provider.name,
            "attempt": attempt,
        }
        if fallback_from:
            usage["fallback_from"] = fallback_from
        return ModelResponse(content=response.content, model=response.model, usage=usage)
