from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.document_processing.schemas import ParsedDocument, document_id_from_path


class MarkdownDocumentParser:
    metadata_heading_pattern = re.compile(r"^##\s+Document Metadata\s*$", re.IGNORECASE | re.MULTILINE)
    heading_pattern = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)

    def parse(self, path: Path) -> ParsedDocument:
        return self.parse_text(path.read_text(encoding="utf-8"), source_path=str(path))

    def parse_text(self, text: str, *, source_path: str) -> ParsedDocument:
        metadata = self._extract_metadata(text)
        first_heading = self._first_heading(text)
        title = str(metadata.get("title") or first_heading or document_id_from_path(source_path))
        domain = str(metadata.get("domain") or "general").strip().lower()
        keywords = _split_keywords(str(metadata.get("keywords") or ""))
        return ParsedDocument(
            document_id=document_id_from_path(source_path),
            title=title,
            content=text.strip(),
            source_path=source_path,
            domain=domain,
            sub_domain=str(metadata.get("sub_domain") or metadata.get("subdomain") or "").strip().lower(),
            source_name=str(metadata.get("source") or metadata.get("source_name") or ""),
            source_url=str(metadata.get("source_url") or ""),
            document_type=str(metadata.get("type") or metadata.get("document_type") or "knowledge").strip().lower(),
            language=str(metadata.get("language") or "zh-cn"),
            keywords=keywords,
            metadata=metadata,
        )

    def _extract_metadata(self, text: str) -> dict[str, Any]:
        match = self.metadata_heading_pattern.search(text)
        if not match:
            return {}
        tail = text[match.end() :]
        next_heading = re.search(r"^##\s+", tail, flags=re.MULTILINE)
        block = tail[: next_heading.start()] if next_heading else tail
        metadata: dict[str, Any] = {}
        for line in block.splitlines():
            cleaned = line.strip()
            item = re.match(r"^-\s+\*\*(.+?)\:\*\*\s*(.+?)\s*$", cleaned)
            if not item:
                item = re.match(r"^-\s+(.+?)\:\s*(.+?)\s*$", cleaned)
            if not item:
                continue
            key = _normalize_key(item.group(1))
            metadata[key] = item.group(2).strip()
        return metadata

    def _first_heading(self, text: str) -> str:
        match = self.heading_pattern.search(text)
        return match.group(1).strip() if match else ""


def _normalize_key(value: str) -> str:
    return value.strip().lower().replace(" ", "_").replace("-", "_")


def _split_keywords(value: str) -> list[str]:
    return [part.strip() for part in re.split(r"[,，/]", value) if part.strip()]
