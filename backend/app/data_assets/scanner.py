from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.data_assets.schemas import DataAssetRecord


class DataAssetScanner:
    def __init__(self, *, root_path: Path) -> None:
        self.root_path = root_path

    def scan(self, *, domains: list[str] | None = None) -> list[DataAssetRecord]:
        normalized_domains = {domain.strip().lower() for domain in domains or [] if domain.strip()}
        dataset_root = self.root_path / "datasets"
        if not dataset_root.exists():
            return []
        records: list[DataAssetRecord] = []
        for csv_path in sorted(dataset_root.rglob("*.csv")):
            domain = csv_path.parent.name.lower()
            if normalized_domains and domain not in normalized_domains:
                continue
            metadata_path = _metadata_path_for(csv_path)
            if not metadata_path.exists():
                continue
            try:
                metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            records.append(_record_from_metadata(csv_path=csv_path, metadata_path=metadata_path, metadata=metadata, fallback_domain=domain))
        return records


def _metadata_path_for(csv_path: Path) -> Path:
    return csv_path.with_name(f"{csv_path.stem}.metadata.json")


def _record_from_metadata(*, csv_path: Path, metadata_path: Path, metadata: dict[str, Any], fallback_domain: str) -> DataAssetRecord:
    source = metadata.get("source") if isinstance(metadata.get("source"), dict) else {}
    schema_info = metadata.get("schema_info") if isinstance(metadata.get("schema_info"), dict) else {}
    return DataAssetRecord(
        dataset_id=str(metadata.get("dataset_id") or csv_path.stem),
        title=str(metadata.get("title") or csv_path.stem),
        domain=str(metadata.get("domain") or fallback_domain).lower(),
        subdomain=str(metadata.get("subdomain") or metadata.get("sub_domain") or ""),
        csv_path=str(csv_path),
        metadata_path=str(metadata_path),
        source_name=str(source.get("name") or ""),
        source_url=str(source.get("url") or ""),
        format=str(metadata.get("format") or "csv"),
        row_count=int(schema_info.get("row_count") or 0),
        column_count=int(schema_info.get("column_count") or 0),
        tags=[str(tag) for tag in metadata.get("tags", []) if str(tag).strip()] if isinstance(metadata.get("tags"), list) else [],
        metadata=metadata,
    )
