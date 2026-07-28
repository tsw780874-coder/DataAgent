from __future__ import annotations

import hashlib
import re

from app.document_processing.schemas import DocumentChunk, ParsedDocument


class MarkdownTextChunker:
    def __init__(self, *, chunk_size: int = 1200, chunk_overlap: int = 150) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive")
        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be >= 0 and smaller than chunk_size")
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk(self, document: ParsedDocument) -> list[DocumentChunk]:
        sections = self._sections(document.content)
        chunks: list[DocumentChunk] = []
        for section_title, section_text in sections:
            for piece in self._split_text(section_text.strip()):
                if not piece:
                    continue
                chunk_index = len(chunks)
                content_hash = _content_hash(piece)
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{document.document_id}:{chunk_index}:{content_hash[:12]}",
                        document_id=document.document_id,
                        title=document.title,
                        section_title=section_title or document.title,
                        content=piece,
                        content_hash=content_hash,
                        chunk_index=chunk_index,
                        token_count=_rough_token_count(piece),
                        source_path=document.source_path,
                        domain=document.domain,
                        sub_domain=document.sub_domain,
                        source_name=document.source_name,
                        source_url=document.source_url,
                        document_type=document.document_type,
                        language=document.language,
                        keywords=document.keywords,
                        metadata=document.metadata,
                    )
                )
        return chunks

    def _sections(self, text: str) -> list[tuple[str, str]]:
        matches = list(re.finditer(r"^(#{1,3})\s+(.+?)\s*$", text, flags=re.MULTILINE))
        if not matches:
            return [("", text)]
        sections: list[tuple[str, str]] = []
        for index, match in enumerate(matches):
            start = match.start()
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            title = match.group(2).strip()
            body = text[start:end].strip()
            if body:
                sections.append((title, body))
        return sections

    def _split_text(self, text: str) -> list[str]:
        if len(text) <= self.chunk_size:
            return [text]
        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(len(text), start + self.chunk_size)
            split_at = text.rfind("\n", start, end)
            if split_at <= start:
                split_at = end
            chunks.append(text[start:split_at].strip())
            if split_at >= len(text):
                break
            start = max(start + 1, split_at - self.chunk_overlap)
        return [chunk for chunk in chunks if chunk]


def _content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _rough_token_count(content: str) -> int:
    ascii_words = len(re.findall(r"[A-Za-z0-9_]+", content))
    cjk_chars = len(re.findall(r"[\u4e00-\u9fff]", content))
    return max(1, ascii_words + cjk_chars)
