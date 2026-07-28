import asyncio
import unittest

from app.models.gateway import ModelRequest, ModelResponse
from app.models.provider import ModelProvider, ModelProviderError
from app.models.providers.groq import GroqProvider
from app.models.router import ModelRouter, ModelTaskType
from app.models.service import DefaultModelGateway


class StubProvider(ModelProvider):
    def __init__(
        self,
        *,
        provider_name: str,
        supported_models: set[str],
        failures_before_success: int = 0,
        delay_seconds: float = 0,
    ) -> None:
        self.provider_name = provider_name
        self.supported_models = supported_models
        self.failures_before_success = failures_before_success
        self.delay_seconds = delay_seconds
        self.calls = 0

    @property
    def name(self) -> str:
        return self.provider_name

    def supports(self, model: str) -> bool:
        return model in self.supported_models

    async def complete(self, request: ModelRequest) -> ModelResponse:
        self.calls += 1
        if self.delay_seconds:
            await asyncio.sleep(self.delay_seconds)
        if self.failures_before_success > 0:
            self.failures_before_success -= 1
            raise ModelProviderError("temporary provider failure")
        return ModelResponse(
            content=f"{self.name}:{request.model}",
            model=request.model or "unknown",
            usage={"input_tokens": 10, "output_tokens": 5},
        )


class ModelRouterTests(unittest.TestCase):
    def test_selects_model_by_task_type(self) -> None:
        router = ModelRouter()

        self.assertEqual(
            router.select_route(ModelTaskType.SIMPLE).primary_model,
            "glm-4.7-flash",
        )
        self.assertIn("groq", router.select_route(ModelTaskType.SIMPLE).fallback_models)
        self.assertEqual(
            router.select_route(ModelTaskType.NORMAL_ANALYSIS).primary_model,
            "deepseek-v4-flash",
        )
        self.assertEqual(
            router.select_route(ModelTaskType.COMPLEX_REASONING).primary_model,
            "deepseek-v4-pro",
        )


class ProviderAliasTests(unittest.TestCase):
    def test_groq_product_alias_maps_to_real_provider_model_id(self) -> None:
        provider = GroqProvider(api_key="test-key")

        self.assertTrue(provider.supports("groq"))
        self.assertEqual(provider.api_model_for("groq"), "llama-3.1-8b-instant")


class DefaultModelGatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_retries_transient_provider_errors_before_success(self) -> None:
        provider = StubProvider(
            provider_name="deepseek",
            supported_models={"deepseek-v4-flash"},
            failures_before_success=1,
        )
        gateway = DefaultModelGateway(providers=[provider], max_retries=2)

        response = await gateway.complete(
            ModelRequest(
                messages=[{"role": "user", "content": "Analyze revenue"}],
                task_type=ModelTaskType.NORMAL_ANALYSIS,
            )
        )

        self.assertEqual(response.content, "deepseek:deepseek-v4-flash")
        self.assertEqual(provider.calls, 2)
        self.assertEqual(response.usage["total_tokens"], 15)
        self.assertGreater(response.usage["cost_usd"], 0)

    async def test_falls_back_when_primary_model_times_out(self) -> None:
        slow_glm = StubProvider(
            provider_name="glm",
            supported_models={"glm-4.7-flash"},
            delay_seconds=0.05,
        )
        fast_groq = StubProvider(
            provider_name="groq",
            supported_models={"groq"},
        )
        gateway = DefaultModelGateway(
            providers=[slow_glm, fast_groq],
            max_retries=1,
            timeout_seconds=0.01,
        )

        response = await gateway.complete(
            ModelRequest(
                messages=[{"role": "user", "content": "Summarize this"}],
                task_type=ModelTaskType.SIMPLE,
            )
        )

        self.assertEqual(response.model, "groq")
        self.assertEqual(response.usage["fallback_from"], "glm-4.7-flash")
        self.assertEqual(fast_groq.calls, 1)


if __name__ == "__main__":
    unittest.main()
