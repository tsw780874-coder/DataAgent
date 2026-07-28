from app.models.providers.openai_compatible import (
    OpenAICompatibleProvider,
    OpenAICompatibleProviderConfig,
)


class QwenProvider(OpenAICompatibleProvider):
    def __init__(self, *, api_key: str, base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1") -> None:
        super().__init__(
            OpenAICompatibleProviderConfig(
                name="qwen",
                base_url=base_url,
                api_key=api_key,
                supported_models={"qwen3.6-flash"},
            )
        )
