"""Async PostgreSQL connection pool and query helpers using psycopg 3 (D1)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool, PoolClosed, PoolTimeout


class DatabaseUnavailableError(RuntimeError):
    """Raised when the database cannot be reached or a pool error occurs."""


_pool: AsyncConnectionPool | None = None


async def open_pool(database_url: str) -> AsyncConnectionPool:
    """Create and open the async connection pool (max_size=10)."""
    global _pool
    if _pool is not None:
        return _pool

    pool = AsyncConnectionPool(
        conninfo=database_url,
        min_size=0,
        max_size=10,
        open=False,
        kwargs={"row_factory": dict_row, "connect_timeout": 3},
    )
    await pool.open(wait=False)
    _pool = pool
    return pool


async def close_pool() -> None:
    """Close the async connection pool if it is open."""
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def get_pool() -> AsyncConnectionPool:
    """Return the active connection pool or raise DatabaseUnavailableError."""
    if _pool is None:
        raise DatabaseUnavailableError("Database connection pool is not initialized.")
    return _pool


async def fetch_one(
    query: str, params: Sequence[Any] | dict[str, Any] | None = None
) -> dict[str, Any] | None:
    """Execute a query and return a single row as a dict, or None."""
    pool = get_pool()
    try:
        async with pool.connection(timeout=3.0) as conn:
            async with conn.cursor() as cur:
                await cur.execute(query, params)
                row = await cur.fetchone()
                return dict(row) if row is not None else None
    except (psycopg.Error, PoolTimeout, PoolClosed, TimeoutError, OSError) as exc:
        raise DatabaseUnavailableError("Database query failed.") from exc


async def fetch_all(
    query: str, params: Sequence[Any] | dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    """Execute a query and return all rows as a list of dicts."""
    pool = get_pool()
    try:
        async with pool.connection(timeout=3.0) as conn:
            async with conn.cursor() as cur:
                await cur.execute(query, params)
                rows = await cur.fetchall()
                return [dict(row) for row in rows]
    except (psycopg.Error, PoolTimeout, PoolClosed, TimeoutError, OSError) as exc:
        raise DatabaseUnavailableError("Database query failed.") from exc


async def execute(
    query: str, params: Sequence[Any] | dict[str, Any] | None = None
) -> int:
    """Execute a statement and return affected row count."""
    pool = get_pool()
    try:
        async with pool.connection(timeout=3.0) as conn:
            async with conn.cursor() as cur:
                await cur.execute(query, params)
                return cur.rowcount
    except (psycopg.Error, PoolTimeout, PoolClosed, TimeoutError, OSError) as exc:
        raise DatabaseUnavailableError("Database statement failed.") from exc


async def check_db() -> bool:
    """Return True if the database answers SELECT 1, False otherwise."""
    try:
        row = await fetch_one("SELECT 1 AS ok")
        return row is not None and row.get("ok") == 1
    except DatabaseUnavailableError:
        return False
