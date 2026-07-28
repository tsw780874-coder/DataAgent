from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPricing:
    input_per_1k_usd: float
    output_per_1k_usd: float


DEFAULT_MODEL_PRICING: dict[str, ModelPricing] = {
    "deepseek-v4-pro": ModelPricing(input_per_1k_usd=0.0020, output_per_1k_usd=0.0080),
    "deepseek-v4-flash": ModelPricing(input_per_1k_usd=0.0005, output_per_1k_usd=0.0015),
    "qwen3.6-flash": ModelPricing(input_per_1k_usd=0.0003, output_per_1k_usd=0.0010),
    "glm-4.7-flash": ModelPricing(input_per_1k_usd=0.0003, output_per_1k_usd=0.0010),
    "groq": ModelPricing(input_per_1k_usd=0.0002, output_per_1k_usd=0.0008),
}


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def estimate_input_tokens(messages: list[dict[str, str]]) -> int:
    return sum(estimate_tokens(message.get("content", "")) for message in messages)


def estimate_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    pricing = DEFAULT_MODEL_PRICING.get(model, ModelPricing(0.0005, 0.0015))
    return round(
        (input_tokens / 1000 * pricing.input_per_1k_usd)
        + (output_tokens / 1000 * pricing.output_per_1k_usd),
        8,
    )
