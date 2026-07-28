from app.models.providers.openai_compatible import (
    OpenAICompatibleProvider,
    OpenAICompatibleProviderConfig,
)


class DeepSeekProvider(OpenAICompatibleProvider):
    def __init__(self, *, api_key: str, base_url: str = "https://api.deepseek.com/v1") -> None:
        super().__init__(
            OpenAICompatibleProviderConfig(
                name="deepseek",
                base_url=base_url,
                api_key=api_key,
                supported_models={"deepseek-v4-pro", "deepseek-v4-flash"},
            )
        )
