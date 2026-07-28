from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


PROVIDER_NAMES = ("tavily", "brave", "baidu_qianfan", "tianapi_hot_rank", "alapi_hot_rank")


class OnlineSearchConfigUpdate(BaseModel):
    enabled: bool = False
    provider: str = Field(default="auto", max_length=64)
    tavily_api_key: str | None = Field(default=None, max_length=512)
    brave_search_api_key: str | None = Field(default=None, max_length=512)
    baidu_qianfan_search_api_key: str | None = Field(default=None, max_length=512)
    tianapi_hot_rank_api_key: str | None = Field(default=None, max_length=512)
    alapi_hot_rank_api_key: str | None = Field(default=None, max_length=512)
    timeout_seconds: float | None = Field(default=None, ge=1, le=60)


class OnlineSearchConfigRead(BaseModel):
    enabled: bool
    provider: str
    configured_providers: dict[str, bool]
    timeout_seconds: float
    updated_at: str | None = None


class OnlineSearchTestRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    query: str = Field(default="当下比较火热的游戏", min_length=1, max_length=500)
    provider: str | None = Field(default=None, max_length=64)
    api_key: str | None = Field(default=None, max_length=512)
    mock_response: dict | None = Field(default=None, alias="_mock_response")


class OnlineSearchTestResult(BaseModel):
    ok: bool
    provider: str
    message: str
    result_count: int = 0


class OnlineSearchLogRead(BaseModel):
    id: str
    user_id: str
    provider: str
    query: str
    ok: bool
    result_count: int
    error: str
    created_at: str
