from app.models.providers.openai_compatible import (
    OpenAICompatibleProvider,
    OpenAICompatibleProviderConfig,
)


class GroqProvider(OpenAICompatibleProvider):
    def __init__(self, *, api_key: str, base_url: str = "https://api.groq.com/openai/v1") -> None:
        super().__init__(
            OpenAICompatibleProviderConfig(
                name="groq",
                base_url=base_url,
                api_key=api_key,
                supported_models={"groq"},
                model_aliases={"groq": "llama-3.1-8b-instant"},
            )
        )
