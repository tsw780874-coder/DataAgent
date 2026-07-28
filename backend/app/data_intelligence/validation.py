from __future__ import annotations

from app.data_intelligence.schemas import RetrievedDataset


class DataValidator:
    def is_valid(self, dataset: RetrievedDataset, *, requires_citations: bool) -> bool:
        if dataset.row_count <= 0:
            return False
        if requires_citations and dataset.source_type in {"web_search", "news_search", "vector"}:
            if "url" not in dataset.frame.columns:
                return False
            return bool(dataset.frame["url"].fillna("").astype(str).str.len().gt(0).any())
        return True
