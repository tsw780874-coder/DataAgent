from __future__ import annotations

from pathlib import Path


class RagDocumentScanner:
    def __init__(self, *, root_path: Path) -> None:
        self.root_path = root_path

    def scan(self, *, domains: list[str] | None = None) -> list[Path]:
        normalized_domains = {domain.strip().lower() for domain in domains or [] if domain.strip()}
        knowledge_root = self.root_path / "knowledge"
        if not knowledge_root.exists():
            return []
        paths: list[Path] = []
        for path in sorted(knowledge_root.rglob("*.md")):
            domain = path.parent.name.lower()
            if normalized_domains and domain not in normalized_domains:
                continue
            paths.append(path)
        return paths
