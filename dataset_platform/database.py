"""Database engine and session management for NeuroVerse EMDIP.

Provides both synchronous (for Alembic migrations) and asynchronous
(for FastAPI request handling) session factories.
"""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.types import JSON

from dataset_platform.configs.settings import settings
from dataset_platform.mri.models import Base as MRIMRIBase


def _is_sqlite_url(url: str) -> bool:
    return "sqlite" in url.lower()


def _normalize_database_url(url: str) -> str:
    """Use a file-backed SQLite database for test runs to avoid in-memory isolation issues."""
    if _is_sqlite_url(url) and (":memory:" in url.lower() or url.lower().endswith(":memory:")):
        env_name = os.getenv("ENVIRONMENT", "").lower()
        is_test_mode = bool(os.getenv("PYTEST_CURRENT_TEST")) or env_name in {"test", "testing"}
        if is_test_mode:
            return "sqlite:///./dataset_platform_test.db"
    return url


# Force a SQLite-compatible JSON type for tests and local dev.
try:
    from sqlalchemy.dialects.postgresql import JSONB as PGJSONB
except Exception:  # pragma: no cover
    PGJSONB = JSON  # type: ignore[assignment]

database_url_from_env = os.getenv("DATABASE_URL") or os.getenv("database_url") or settings.database_url
sync_url = _normalize_database_url(database_url_from_env)

if _is_sqlite_url(sync_url):
    from sqlalchemy.sql import sqltypes
    if not hasattr(sqltypes, "JSONB"):
        sqltypes.JSONB = JSON  # type: ignore[attr-defined]

    from sqlalchemy.dialects.sqlite.base import SQLiteTypeCompiler
    if not hasattr(SQLiteTypeCompiler, "visit_JSONB"):
        SQLiteTypeCompiler.visit_JSONB = lambda self, type_, **kw: self.visit_JSON(type_, **kw)

# ── Sync engine (Alembic, scripts) ─────────────────────────────────────
engine_kwargs = {"echo": False, "pool_pre_ping": True}
if _is_sqlite_url(sync_url):
    engine_kwargs.update({
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool,
    })
engine = create_engine(sync_url, **engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

# ── Async engine (FastAPI) ─────────────────────────────────────────────
_async_url = sync_url.replace("psycopg", "psycopg_async", 1) if "psycopg" in sync_url else sync_url
if _is_sqlite_url(sync_url):
    _async_url = _async_url.replace("sqlite://", "sqlite+aiosqlite://", 1)

async_engine_kwargs = {
    "echo": False,
    "pool_pre_ping": True,
}
if _is_sqlite_url(sync_url):
    async_engine_kwargs.update({
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool,
    })
else:
    async_engine_kwargs.update(
        {
            "pool_size": settings.database_pool_size,
            "max_overflow": settings.database_max_overflow,
        }
    )
async_engine = create_async_engine(_async_url, **async_engine_kwargs)
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


# Expose a backend-compatible JSON type for models and migrations.
JSONType = JSON if _is_sqlite_url(sync_url) else PGJSONB


# ── Dependency helpers ─────────────────────────────────────────────────

async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def get_sync_session() -> Session:
    """Return a sync session — caller must close."""
    return SessionLocal()


def initialize_database() -> None:
    """Create tables for the configured database if needed."""
    Base.metadata.create_all(bind=engine)
    MRIMRIBase.metadata.create_all(bind=engine)


@asynccontextmanager
async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Async context-manager for use outside FastAPI (e.g. Celery tasks)."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
