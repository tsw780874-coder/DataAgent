"""File path whitelist for CSV/Parquet data access."""

from __future__ import annotations

from pathlib import Path


class FilePathWhitelist:
    """Restricts file-based data sources to approved directories."""

    def __init__(self, allowed_paths: list[str | Path] | None = None) -> None:
        self._allowed = [Path(p).resolve() for p in (allowed_paths or [])]

    def add_path(self, path: str | Path) -> None:
        resolved = Path(path).resolve()
        if resolved not in self._allowed:
            self._allowed.append(resolved)

    def is_allowed(self, file_path: str | Path) -> bool:
        resolved = Path(file_path).resolve()
        return any(self._is_under(resolved, allowed) for allowed in self._allowed)

    @staticmethod
    def _is_under(target: Path, directory: Path) -> bool:
        try:
            target.relative_to(directory)
            return True
        except ValueError:
            return False
