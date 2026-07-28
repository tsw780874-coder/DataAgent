from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class OnlineSearchRequest:
    query: str
    limit: int = 10
    freshness_days: int = 7
    require_citations: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "query", self.query.strip())
        object.__setattr__(self, "limit", max(1, min(int(self.limit), 10)))
        object.__setattr__(self, "freshness_days", max(1, min(int(self.freshness_days), 90)))


@dataclass(frozen=True)
class OnlineSearchResult:
    title: str
    url: str
    source: str
    snippet: str
    published_at: str | None = None
    credibility_score: float = 0.0

    def to_dict(self) -> dict[str, str | float | None]:
        return asdict(self)


@dataclass(frozen=True)
class OnlineSearchResponse:
    query: str
    results: list[OnlineSearchResult]
    freshness_days: int
    provider: str

    def to_rows(self) -> list[dict[str, str | float | None]]:
        return [{**result.to_dict(), "provider": self.provider} for result in self.results]
