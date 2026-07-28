from __future__ import annotations

from typing import Any

import pandas as pd

from app.data_intelligence.schemas import (
    FusedDataset,
    FusionConflict,
    RetrievedDataset,
    SourceCredibility,
    SourceFreshness,
)


class DataFusionEngine:
    # ── credibility calibration ──────────────────────────────────────
    _source_type_credibility: dict[str, float] = {
        "database": 0.90,
        "knowledge_graph": 0.85,
        "entity_lookup": 0.80,
        "finance_data": 0.78,
        "weather": 0.75,
        "ocr": 0.70,
        "life_index": 0.65,
        "media_search": 0.55,
        "web_search": 0.50,
        "hot_rank": 0.45,
        "web_crawler": 0.40,
        "price_query": 0.60,
        "news_search": 0.55,
        "api": 0.50,
    }

    _level_credibility_bonus: dict[str, float] = {
        "enterprise": 0.08,
        "domain": 0.05,
        "web_search": 0.00,
        "rag": 0.03,
        "fallback": -0.30,
    }

    # ── freshness calibration ────────────────────────────────────────
    _source_type_freshness: dict[str, float] = {
        "hot_rank": 0.95,
        "weather": 0.95,
        "finance_data": 0.88,
        "web_search": 0.82,
        "news_search": 0.80,
        "price_query": 0.75,
        "life_index": 0.70,
        "media_search": 0.65,
        "entity_lookup": 0.50,
        "knowledge_graph": 0.45,
        "ocr": 0.40,
        "web_crawler": 0.40,
        "database": 0.60,
        "api": 0.50,
    }

    # ── public API ───────────────────────────────────────────────────

    def fuse(self, datasets: list[RetrievedDataset]) -> FusedDataset:
        if not datasets:
            return FusedDataset(
                frame=pd.DataFrame(),
                row_count=0,
                sources=[],
                citations=[],
                confidence=0.0,
                warnings=["没有可融合的数据集"],
            )

        credibility_scores = self._score_credibility(datasets)
        freshness_scores = self._score_freshness(datasets)
        deduped = self._deduplicate(datasets, credibility_scores)
        conflicts = self._detect_conflicts(deduped)

        frames: list[pd.DataFrame] = []
        sources: list[dict[str, Any]] = []
        citations: list[dict[str, Any]] = []
        warnings: list[str] = []

        for dataset in deduped:
            frame = dataset.frame.copy()
            frame["_source_id"] = dataset.source_id
            frame["_retrieval_level"] = dataset.level.value
            frames.append(frame)

            cred = next((c for c in credibility_scores if c.source_id == dataset.source_id), None)
            fresh = next((f for f in freshness_scores if f.source_id == dataset.source_id), None)

            sources.append(
                {
                    "source_id": dataset.source_id,
                    "level": dataset.level.value,
                    "source_type": dataset.source_type,
                    "provider": dataset.provider,
                    "row_count": dataset.row_count,
                    "credibility": cred.score if cred else 0.5,
                    "credibility_reason": cred.reason if cred else "unknown",
                    "freshness": fresh.score if fresh else 0.5,
                    "freshness_reason": fresh.reason if fresh else "unknown",
                }
            )
            citations.extend(self._citations(dataset))

        fused = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

        # ── composite confidence ──────────────────────────────────
        avg_credibility = (
            sum(c.score for c in credibility_scores) / len(credibility_scores)
            if credibility_scores
            else 0.5
        )
        avg_freshness = (
            sum(f.score for f in freshness_scores) / len(freshness_scores)
            if freshness_scores
            else 0.5
        )
        source_count_bonus = min(0.10, 0.03 * len(deduped))
        citation_bonus = 0.08 if citations else 0.0
        conflict_penalty = -0.05 * len(conflicts)

        confidence = round(
            min(0.95, max(0.10, avg_credibility * 0.40 + avg_freshness * 0.30 + 0.20 + source_count_bonus + citation_bonus + conflict_penalty)),
            4,
        )

        if conflicts:
            warnings.append(f"检测到 {len(conflicts)} 个数据冲突: {'; '.join(c.description for c in conflicts)}")

        return FusedDataset(
            frame=fused,
            row_count=int(len(fused)),
            sources=sources,
            citations=citations,
            confidence=confidence,
            warnings=warnings,
        )

    # ── scoring methods ──────────────────────────────────────────────

    def _score_credibility(self, datasets: list[RetrievedDataset]) -> list[SourceCredibility]:
        scores: list[SourceCredibility] = []
        for ds in datasets:
            base = self._source_type_credibility.get(ds.source_type, 0.45)
            level_bonus = self._level_credibility_bonus.get(ds.level.value, 0.0)
            row_bonus = min(0.05, 0.01 * ds.row_count) if ds.row_count > 0 else 0.0
            score = round(min(0.95, max(0.10, base + level_bonus + row_bonus)), 4)
            scores.append(
                SourceCredibility(
                    source_id=ds.source_id,
                    score=score,
                    reason=f"source_type={ds.source_type}({base:.2f}) + level={ds.level.value}({level_bonus:+.2f}) + rows={ds.row_count}",
                )
            )
        return scores

    def _score_freshness(self, datasets: list[RetrievedDataset]) -> list[SourceFreshness]:
        scores: list[SourceFreshness] = []
        for ds in datasets:
            base = self._source_type_freshness.get(ds.source_type, 0.50)
            score = round(min(0.95, max(0.10, base)), 4)
            scores.append(
                SourceFreshness(
                    source_id=ds.source_id,
                    score=score,
                    reason=f"source_type={ds.source_type} baseline={base:.2f}",
                )
            )
        return scores

    # ── dedup & conflict ─────────────────────────────────────────────

    def _deduplicate(
        self,
        datasets: list[RetrievedDataset],
        credibility_scores: list[SourceCredibility],
    ) -> list[RetrievedDataset]:
        seen_urls: set[str] = set()
        cred_map = {c.source_id: c.score for c in credibility_scores}
        kept: list[RetrievedDataset] = []

        for ds in datasets:
            if "url" not in ds.frame.columns:
                kept.append(ds)
                continue
            mask = pd.Series([True] * len(ds.frame), index=ds.frame.index)
            for idx, row in ds.frame.iterrows():
                url = str(row.get("url") or "")
                if url and url in seen_urls:
                    mask.iloc[idx] = False  # type: ignore[call-overload]
                elif url:
                    seen_urls.add(url)
            filtered = ds.frame.loc[mask]
            if len(filtered) > 0:
                kept.append(
                    RetrievedDataset(
                        source_id=ds.source_id,
                        level=ds.level,
                        source_type=ds.source_type,
                        provider=ds.provider,
                        query=ds.query,
                        frame=filtered,
                        raw_result=ds.raw_result,
                    )
                )
        return kept

    def _detect_conflicts(self, datasets: list[RetrievedDataset]) -> list[FusionConflict]:
        conflicts: list[FusionConflict] = []
        titles_by_source: list[tuple[str, str, str]] = []
        for ds in datasets:
            if "title" not in ds.frame.columns:
                continue
            for _, row in ds.frame.iterrows():
                title = str(row.get("title") or "")
                if title:
                    titles_by_source.append((title, ds.source_id, ds.provider))

        for i in range(len(titles_by_source)):
            for j in range(i + 1, len(titles_by_source)):
                title_a, src_a, prov_a = titles_by_source[i]
                title_b, src_b, prov_b = titles_by_source[j]
                if src_a == src_b:
                    continue
                if _titles_conflict(title_a, title_b):
                    conflicts.append(
                        FusionConflict(
                            source_a=f"{prov_a}({src_a})",
                            source_b=f"{prov_b}({src_b})",
                            field="title",
                            description=f"'{title_a[:40]}' vs '{title_b[:40]}'",
                        )
                    )
        return conflicts[:10]

    # ── citations ────────────────────────────────────────────────────

    def _citations(self, dataset: RetrievedDataset) -> list[dict[str, Any]]:
        if "url" not in dataset.frame.columns:
            return []
        citations: list[dict[str, Any]] = []
        for _, row in dataset.frame.iterrows():
            url = str(row.get("url") or "")
            if not url or url.startswith("'"):
                continue
            citations.append(
                {
                    "title": str(row.get("title") or row.get("name") or url),
                    "url": url,
                    "source": str(row.get("source") or dataset.provider or dataset.source_type),
                    "level": dataset.level.value,
                }
            )
        return citations


def _titles_conflict(a: str, b: str) -> bool:
    """Heuristic: two titles may conflict if they share key terms but have opposite sentiment markers."""
    negation_words = ["不", "无", "跌", "降", "下跌", "下降", "下滑", "暴跌", "No", "not"]
    positive_words = ["涨", "升", "上涨", "上升", "增长", "新高", "Yes"]
    a_lower = a.lower()
    b_lower = b.lower()
    a_neg = any(w in a_lower for w in negation_words)
    b_neg = any(w in b_lower for w in negation_words)
    a_pos = any(w in a_lower for w in positive_words)
    b_pos = any(w in b_lower for w in positive_words)
    if not ((a_neg and b_pos) or (a_pos and b_neg)):
        return False
    # use character bigram overlap for CJK, word overlap for Latin
    a_tokens = _tokenize(a_lower)
    b_tokens = _tokenize(b_lower)
    overlap = len(set(a_tokens) & set(b_tokens))
    return overlap >= 3


def _tokenize(text: str) -> list[str]:
    """Tokenize into character bigrams for CJK, space-split words for Latin."""
    has_cjk = any("一" <= c <= "鿿" for c in text)
    if has_cjk:
        chars = [c for c in text if c.isalnum()]
        if len(chars) >= 2:
            return ["".join(chars[i : i + 2]) for i in range(len(chars) - 1)]
        return chars
    return text.split()
