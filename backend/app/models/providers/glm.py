from app.models.providers.openai_compatible import (
    OpenAICompatibleProvider,
    OpenAICompatibleProviderConfig,
)


class GLMProvider(OpenAICompatibleProvider):
    def __init__(self, *, api_key: str, base_url: str = "https://open.bigmodel.cn/api/paas/v4") -> None:
        super().__init__(
            OpenAICompatibleProviderConfig(
                name="glm",
                base_url=base_url,
                api_key=api_key,
                supported_models={"glm-4.7-flash"},
            )
        )
