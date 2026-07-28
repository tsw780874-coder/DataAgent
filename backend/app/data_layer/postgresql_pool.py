"""Async PostgreSQL connection pool for production deployments.

Lazy-loads psycopg so the app can start without it installed.
"""

from __future__ import annotations

from typing import Any

from app.data_layer.connections import DatabaseSettings


class PostgreSQLConnectionPool:
    """Thin wrapper around psycopg AsyncConnectionPool.

    Usage:
        pool = PostgreSQLConnectionPool(DatabaseSettings(...))
        async with pool.acquire() as conn:
            ...
    """

    def __init__(self, settings: DatabaseSettings, *, min_size: int = 2, max_size: int = 10) -> None:
        self.settings = settings
        self._min_size = min_size
        self._max_size = max_size
        self._pool: Any = None

    async def _ensure_pool(self) -> Any:
        if self._pool is not None:
            return self._pool
        try:
            import psycopg
        except ImportError as exc:
            raise RuntimeError("psycopg is required for PostgreSQL connection pooling") from exc
        self._pool = psycopg.AsyncConnectionPool(
            self.settings2dsn(),
            min_size=self._min_size,
            max_size=self._max_size,
            open=False,
        )
        await self._pool.open()
        return self._pool

    def settings2dsn(self) -> str:
        s = self.settings
        dsn = f"postgresql://{s.user}:{s.password}@{s.host}:{s.port}/{s.database}"
        if s.sslmode:
            dsn = f"{dsn}?sslmode={s.sslmode}"
        return dsn

    async def acquire(self) -> Any:
        pool = await self._ensure_pool()
        return await pool.connection()

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None
