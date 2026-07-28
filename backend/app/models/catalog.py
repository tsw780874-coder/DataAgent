from __future__ import annotations

from dataclasses import dataclass

from app.core.config import Settings


@dataclass(frozen=True)
class ModelCatalogItem:
    id: str
    provider: str
    display_name: str
    task_profile: str
    api_key_configured: bool
    enabled: bool = True
    timeout_seconds: float = 30
    max_retries: int = 2


def build_model_catalog(settings: Settings) -> list[ModelCatalogItem]:
    deepseek_configured = bool(settings.deepseek_api_key.strip())
    qwen_configured = bool(settings.qwen_api_key.strip())
    glm_configured = bool(settings.glm_api_key.strip())
    groq_configured = bool(settings.groq_api_key.strip())

    return [
        ModelCatalogItem(
            id="deepseek-v4-pro",
            provider="deepseek",
            display_name="DeepSeek V4 Pro",
            task_profile="complex_reasoning",
            api_key_configured=deepseek_configured,
            timeout_seconds=60,
        ),
        ModelCatalogItem(
            id="deepseek-v4-flash",
            provider="deepseek",
            display_name="DeepSeek V4 Flash",
            task_profile="normal_analysis",
            api_key_configured=deepseek_configured,
        ),
        ModelCatalogItem(
            id="qwen3.6-flash",
            provider="qwen",
            display_name="Qwen 3.6 Flash",
            task_profile="simple_fallback",
            api_key_configured=qwen_configured,
        ),
        ModelCatalogItem(
            id="glm-4.7-flash",
            provider="glm",
            display_name="GLM 4.7 Flash",
            task_profile="simple",
            api_key_configured=glm_configured,
        ),
        ModelCatalogItem(
            id="groq",
            provider="groq",
            display_name="Groq",
            task_profile="simple_fallback",
            api_key_configured=groq_configured,
        ),
    ]
