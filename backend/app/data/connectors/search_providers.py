from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import httpx

from app.data.connectors.online_schemas import OnlineSearchRequest, OnlineSearchResponse, OnlineSearchResult


class SearchProviderError(RuntimeError):
    pass


@dataclass(frozen=True)
class SearchProviderConfig:
    name: str
    base_url: str
    api_key: str
    timeout_seconds: float = 10
    transport: httpx.AsyncBaseTransport | None = None


class OnlineSearchProvider(ABC):
    @abstractmethod
    async def search(self, request: OnlineSearchRequest) -> OnlineSearchResponse:
        raise NotImplementedError


class TavilySearchProvider(OnlineSearchProvider):
    def __init__(self, config: SearchProviderConfig) -> None:
        self.config = config

    async def search(self, request: OnlineSearchRequest) -> OnlineSearchResponse:
        if not self.config.api_key:
            raise SearchProviderError("tavily API key is not configured")

        payload: dict[str, Any] = {
            "query": request.query,
            "max_results": request.limit,
            "topic": "news" if request.freshness_days <= 30 else "general",
            "include_answer": False,
            "include_raw_content": False,
        }
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds, transport=self.config.transport) as client:
                response = await client.post(
                    f"{self.config.base_url.rstrip('/')}/search",
                    headers={
                        "Authorization": f"Bearer {self.config.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise SearchProviderError(str(exc)) from exc

        data = response.json()
        results = [
            OnlineSearchResult(
                title=str(item.get("title") or ""),
                url=str(item.get("url") or ""),
                source=_hostname(str(item.get("url") or "")),
                snippet=str(item.get("content") or item.get("snippet") or ""),
                published_at=item.get("published_date") or item.get("published_at"),
                credibility_score=float(item.get("score") or 0.0),
            )
            for item in data.get("results", [])
            if isinstance(item, dict)
        ]
        return OnlineSearchResponse(
            query=request.query,
            results=results,
            freshness_days=request.freshness_days,
            provider=self.config.name,
        )


class BraveSearchProvider(OnlineSearchProvider):
    def __init__(self, config: SearchProviderConfig) -> None:
        self.config = config

    async def search(self, request: OnlineSearchRequest) -> OnlineSearchResponse:
        if not self.config.api_key:
            raise SearchProviderError("brave API key is not configured")

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds, transport=self.config.transport) as client:
                response = await client.get(
                    f"{self.config.base_url.rstrip('/')}/res/v1/web/search",
                    headers={
                        "X-Subscription-Token": self.config.api_key,
                        "Accept": "application/json",
                    },
                    params={
                        "q": request.query,
                        "count": request.limit,
                    },
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise SearchProviderError(str(exc)) from exc

        data = response.json()
        raw_results = ((data.get("web") or {}).get("results") or []) if isinstance(data, dict) else []
        results = [
            OnlineSearchResult(
                title=str(item.get("title") or ""),
                url=str(item.get("url") or ""),
                source=_hostname(str(item.get("url") or "")),
                snippet=str(item.get("description") or item.get("snippet") or ""),
                published_at=item.get("age"),
                credibility_score=0.75,
            )
            for item in raw_results
            if isinstance(item, dict)
        ]
        return OnlineSearchResponse(
            query=request.query,
            results=results,
            freshness_days=request.freshness_days,
            provider=self.config.name,
        )


class BaiduQianfanSearchProvider(OnlineSearchProvider):
    def __init__(self, config: SearchProviderConfig) -> None:
        self.config = config

    async def search(self, request: OnlineSearchRequest) -> OnlineSearchResponse:
        if not self.config.api_key:
            raise SearchProviderError("baidu_qianfan API key is not configured")

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds, transport=self.config.transport) as client:
                response = await client.post(
                    f"{self.config.base_url.rstrip('/')}/v2/ai_search/web_search",
                    headers={
                        "Authorization": f"Bearer {self.config.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "messages": [
                            {
                                "role": "user",
                                "content": request.query,
                            }
                        ],
                        "search_source": "baidu_search_v2",
                    },
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise SearchProviderError(str(exc)) from exc

        data = response.json()
        raw_results = _first_list(data, ["references", "results", "data", "items"])
        results = [
            OnlineSearchResult(
                title=str(item.get("title") or item.get("name") or ""),
                url=str(item.get("url") or item.get("link") or ""),
                source=str(item.get("site_name") or item.get("source") or _hostname(str(item.get("url") or item.get("link") or ""))),
                snippet=str(item.get("summary") or item.get("snippet") or item.get("content") or item.get("desc") or ""),
                published_at=item.get("date") or item.get("published_at") or item.get("time"),
                credibility_score=float(item.get("score") or 0.8),
            )
            for item in raw_results
            if isinstance(item, dict)
        ]
        return OnlineSearchResponse(query=request.query, results=results, freshness_days=request.freshness_days, provider=self.config.name)


class TianApiHotRankProvider(OnlineSearchProvider):
    def __init__(self, config: SearchProviderConfig) -> None:
        self.config = config

    async def search(self, request: OnlineSearchRequest) -> OnlineSearchResponse:
        if not self.config.api_key:
            raise SearchProviderError("tianapi_hot_rank API key is not configured")

        data: dict[str, Any] = {}
        endpoint = ""
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds, transport=self.config.transport) as client:
                for endpoint, params in self._candidate_endpoints(request):
                    response = await client.get(
                        f"{self.config.base_url.rstrip('/')}{endpoint}",
                        params=params,
                    )
                    response.raise_for_status()
                    data = response.json()
                    if _extract_tianapi_rows(data):
                        break
        except httpx.HTTPError as exc:
            raise SearchProviderError(str(exc)) from exc

        raw_results = _extract_tianapi_rows(data)

        results = [
            OnlineSearchResult(
                title=str(item.get("title") or item.get("word") or ""),
                url=str(item.get("url") or item.get("link") or ""),
                source=str(item.get("source") or _hostname(str(item.get("url") or item.get("link") or "")) or "tianapi"),
                snippet=str(item.get("digest") or item.get("description") or item.get("desc") or item.get("summary") or item.get("hotindex") or ""),
                published_at=item.get("ctime") or item.get("time") or item.get("date"),
                credibility_score=_hot_score(item),
            )
            for item in raw_results
            if isinstance(item, dict)
        ]
        return OnlineSearchResponse(query=request.query, results=results, freshness_days=request.freshness_days, provider=self.config.name)

    def _candidate_endpoints(self, request: OnlineSearchRequest) -> list[tuple[str, dict[str, Any]]]:
        query = request.query
        common = {"key": self.config.api_key}
        if _is_game_query(query):
            return [
                ("/game/index", {**common, "word": query, "num": request.limit}),
                ("/networkhot/index", common),
                ("/toutiaohot/index", common),
            ]
        return [
            ("/networkhot/index", common),
            ("/toutiaohot/index", common),
        ]


class AlapiHotRankProvider(OnlineSearchProvider):
    def __init__(self, config: SearchProviderConfig) -> None:
        self.config = config

    async def search(self, request: OnlineSearchRequest) -> OnlineSearchResponse:
        if not self.config.api_key:
            raise SearchProviderError("alapi_hot_rank API key is not configured")

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds, transport=self.config.transport) as client:
                response = await client.get(
                    f"{self.config.base_url.rstrip('/')}/api/tophub/get",
                    params={
                        "token": self.config.api_key,
                        "type": self.config.name,
                    },
                )
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise SearchProviderError(str(exc)) from exc

        data = response.json()
        raw_results = _first_list(data, ["data", "list", "newslist"])
        results = [
            OnlineSearchResult(
                title=str(item.get("title") or item.get("name") or ""),
                url=str(item.get("link") or item.get("url") or ""),
                source=str(item.get("source") or _hostname(str(item.get("link") or item.get("url") or "")) or "alapi"),
                snippet=str(item.get("desc") or item.get("summary") or item.get("hot") or ""),
                published_at=item.get("time") or item.get("date") or item.get("published_at"),
                credibility_score=_hot_score(item),
            )
            for item in raw_results
            if isinstance(item, dict)
        ]
        return OnlineSearchResponse(query=request.query, results=results, freshness_days=request.freshness_days, provider=self.config.name)


class FreeApiToutiaoHotProvider(OnlineSearchProvider):
    def __init__(self, config: SearchProviderConfig) -> None:
        self.config = config

    async def search(self, request: OnlineSearchRequest) -> OnlineSearchResponse:
        try:
            async with httpx.AsyncClient(timeout=self.config.timeout_seconds, transport=self.config.transport) as client:
                response = await client.get(f"{self.config.base_url.rstrip('/')}/v2/toutiaohotnew")
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise SearchProviderError(str(exc)) from exc

        data = response.json()
        raw_results = _first_list(data, ["data", "list", "newslist"])
        results = [
            OnlineSearchResult(
                title=str(item.get("name") or item.get("title") or ""),
                url=str(item.get("url") or item.get("link") or ""),
                source=str(item.get("source") or "今日头条热点"),
                snippet=str(item.get("desc") or item.get("summary") or item.get("hot") or ""),
                published_at=item.get("time") or item.get("date") or item.get("published_at"),
                credibility_score=0.7,
            )
            for item in raw_results
            if isinstance(item, dict)
        ]
        return OnlineSearchResponse(query=request.query, results=results, freshness_days=request.freshness_days, provider=self.config.name)


class SearchProviderRouter:
    hot_keywords = ("热", "热门", "火热", "热搜", "热榜", "榜单", "排行", "当下", "当前", "最近", "最新")

    def __init__(self, config: dict[str, Any]) -> None:
        self.config = config

    def select_provider(self, request: OnlineSearchRequest) -> OnlineSearchProvider:
        providers = self.select_providers(request)
        if providers:
            return providers[0]
        raise SearchProviderError("No configured online search provider is available")

    def select_providers(self, request: OnlineSearchRequest) -> list[OnlineSearchProvider]:
        explicit = str(self.config.get("provider") or self.config.get("search_provider") or "").lower()
        if explicit and explicit != "auto":
            return [build_search_provider(self.config)]

        query = request.query
        hot_keywords = (
            *self.hot_keywords,
            "热",
            "热门",
            "火热",
            "最火",
            "热搜",
            "热榜",
            "榜单",
            "排行",
            "当下",
            "当前",
            "最近",
            "最新",
            "头条",
        )
        providers: list[OnlineSearchProvider] = []
        if _contains_chinese(query) and any(keyword in query for keyword in hot_keywords):
            if self.config.get("tianapi_hot_rank_api_key"):
                providers.append(_provider("tianapi_hot_rank", self.config))
            if self.config.get("alapi_hot_rank_api_key"):
                providers.append(_provider("alapi_hot_rank", self.config))

        if _contains_chinese(query) and _config_key(self.config, "baidu_qianfan"):
            providers.append(_provider("baidu_qianfan", self.config))
        if self.config.get("brave_api_key"):
            providers.append(_provider("brave", self.config))
        if self.config.get("tavily_api_key"):
            providers.append(_provider("tavily", self.config))
        if self.config.get("tianapi_hot_rank_api_key") and not any(isinstance(provider, TianApiHotRankProvider) for provider in providers):
            providers.append(_provider("tianapi_hot_rank", self.config))
        if self.config.get("alapi_hot_rank_api_key") and not any(isinstance(provider, AlapiHotRankProvider) for provider in providers):
            providers.append(_provider("alapi_hot_rank", self.config))
        providers.append(_provider("freeapi_toutiao_hot", self.config))
        return providers


def build_search_provider(config: dict[str, Any]) -> OnlineSearchProvider:
    provider_name = str(config.get("provider") or config.get("search_provider") or "tavily").lower()
    api_key = str(config.get("api_key") or config.get(f"{provider_name}_api_key") or "")
    timeout_seconds = float(config.get("timeout_seconds") or 10)
    transport = config.get("_http_transport")

    if provider_name == "tavily":
        return TavilySearchProvider(
            SearchProviderConfig(
                name="tavily",
                base_url=str(config.get("base_url") or "https://api.tavily.com"),
                api_key=api_key,
                timeout_seconds=timeout_seconds,
                transport=transport,
            )
        )
    if provider_name == "brave":
        return BraveSearchProvider(
            SearchProviderConfig(
                name="brave",
                base_url=str(config.get("base_url") or "https://api.search.brave.com"),
                api_key=api_key,
                timeout_seconds=timeout_seconds,
                transport=transport,
            )
        )
    if provider_name == "baidu_qianfan":
        return BaiduQianfanSearchProvider(
            SearchProviderConfig(
                name="baidu_qianfan",
                base_url=str(config.get("base_url") or "https://qianfan.baidubce.com"),
                api_key=api_key,
                timeout_seconds=timeout_seconds,
                transport=transport,
            )
        )
    if provider_name == "tianapi_hot_rank":
        return TianApiHotRankProvider(
            SearchProviderConfig(
                name="tianapi_hot_rank",
                base_url=str(config.get("base_url") or "https://apis.tianapi.com"),
                api_key=api_key,
                timeout_seconds=timeout_seconds,
                transport=transport,
            )
        )
    if provider_name == "alapi_hot_rank":
        return AlapiHotRankProvider(
            SearchProviderConfig(
                name="alapi_hot_rank",
                base_url=str(config.get("base_url") or "https://v2.alapi.cn"),
                api_key=api_key,
                timeout_seconds=timeout_seconds,
                transport=transport,
            )
        )
    if provider_name == "freeapi_toutiao_hot":
        return FreeApiToutiaoHotProvider(
            SearchProviderConfig(
                name="freeapi_toutiao_hot",
                base_url=str(config.get("base_url") or "https://tenapi.cn"),
                api_key="",
                timeout_seconds=timeout_seconds,
                transport=transport,
            )
        )
    raise SearchProviderError(f"Unsupported online search provider: {provider_name}")


def _hostname(url: str) -> str:
    try:
        return urlparse(url).netloc or url
    except ValueError:
        return url


def _contains_chinese(value: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in value)


def _is_game_query(value: str) -> bool:
    lowered = value.lower()
    return any(keyword in lowered for keyword in ("游戏", "手游", "端游", "主机", "steam", "game", "gaming"))


def _extract_tianapi_rows(data: dict[str, Any]) -> list[Any]:
    if not isinstance(data, dict):
        return []
    result = data.get("result") or {}
    if isinstance(result, dict):
        rows = result.get("list") or result.get("newslist") or []
        if rows:
            return rows
    return data.get("newslist") or data.get("data") or []


def _provider(provider_name: str, config: dict[str, Any]) -> OnlineSearchProvider:
    provider_config = dict(config)
    provider_config["provider"] = provider_name
    provider_config["api_key"] = _config_key(provider_config, provider_name) or provider_config.get("api_key") or ""
    if provider_name == "brave":
        provider_config["api_key"] = _config_key(provider_config, "brave") or provider_config.get("api_key") or ""
    if provider_name == "tavily":
        provider_config["api_key"] = _config_key(provider_config, "tavily") or provider_config.get("api_key") or ""
    return build_search_provider(provider_config)


def _config_key(config: dict[str, Any], provider_name: str) -> str:
    candidates = [f"{provider_name}_api_key"]
    if provider_name == "baidu_qianfan":
        candidates.append("baidu_qianfan_search_api_key")
    if provider_name == "brave":
        candidates.append("brave_search_api_key")
    for key in candidates:
        value = config.get(key)
        if value:
            return str(value)
    return ""


def _first_list(data: dict[str, Any], keys: list[str]) -> list[Any]:
    for key in keys:
        value = data.get(key)
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            nested = _first_list(value, keys)
            if nested:
                return nested
    return []


def _hot_score(item: dict[str, Any]) -> float:
    if item.get("score") is not None:
        try:
            return float(item["score"])
        except (TypeError, ValueError):
            return 0.8
    return 0.8
