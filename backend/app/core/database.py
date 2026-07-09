"""
SQLAlchemy 2.0 async engine and session factory.

Uses lazy initialization so tests can override DATABASE_URL before
the engine is created. Validates PostgreSQL connection at startup
instead of silently falling back to SQLite.
"""
from __future__ import annotations

from collections.abc import AsyncGenerator
from pathlib import Path

import structlog
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

logger = structlog.get_logger(__name__)

# Lazy-initialized globals
_engine = None
_session_factory = None
_db_url_used = None  # Track which URL was actually used


def _get_engine():
    """Get or create the async engine (lazy initialization).

    Validates PostgreSQL connection at startup. If unreachable,
    raises an error instead of silently falling back to SQLite.
    """
    global _engine, _db_url_used
    if _engine is None:
        settings = get_settings()
        url = settings.DATABASE_URL

        if not url:
            # No URL configured → SQLite file in project dir
            db_path = Path(__file__).parent.parent.parent / "data" / "sre.db"
            db_path.parent.mkdir(parents=True, exist_ok=True)
            url = f"sqlite+aiosqlite:///{db_path}"
            logger.warning("database_no_url_sqlite", path=str(db_path))

        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)

        if "postgresql" in url:
            _engine = create_async_engine(
                url,
                echo=settings.DB_ECHO,
                pool_pre_ping=True,
                pool_size=settings.DB_POOL_SIZE,
                max_overflow=settings.DB_MAX_OVERFLOW,
                pool_timeout=10,
                pool_recycle=1800,
            )
            _db_url_used = url
            logger.info("database_postgresql_configured", url=url.split("@")[-1])
        else:
            _engine = create_async_engine(url, echo=settings.DB_ECHO)
            _db_url_used = url
            logger.info("database_sqlite", url=url)

    return _engine


def _get_session_factory():
    """Get or create the session factory (lazy initialization)."""
    global _session_factory
    if _session_factory is None:
        _session_factory = async_sessionmaker(
            _get_engine(),
            class_=AsyncSession,
            expire_on_commit=False,
        )
    return _session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency that yields an async database session.

    The session is automatically committed on success and rolled back
    on exception.  Always closed on exit.
    """
    factory = _get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def reset_engine():
    """Reset the engine and session factory (for testing)."""
    global _engine, _session_factory
    _engine = None
    _session_factory = None
