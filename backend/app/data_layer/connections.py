from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class DatabaseSettings:
    host: str
    port: int
    database: str
    user: str
    password: str
    sslmode: str | None = None


class PostgreSQLConnectionManager:
    """Connection manager for enterprise structured business data."""

    def __init__(self, settings: DatabaseSettings) -> None:
        self.settings = settings

    def dsn(self, *, mask_password: bool = False) -> str:
        password = "***" if mask_password else self.settings.password
        dsn = f"postgresql://{self.settings.user}:{password}@{self.settings.host}:{self.settings.port}/{self.settings.database}"
        if self.settings.sslmode:
            dsn = f"{dsn}?sslmode={self.settings.sslmode}"
        return dsn

    async def connect(self) -> Any:
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError("psycopg is required for PostgreSQL connections") from exc
        return await psycopg.AsyncConnection.connect(self.dsn())
