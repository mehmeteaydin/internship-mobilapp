from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import datetime, timezone

from sqlalchemy import JSON, event, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


JsonDictType = JSON().with_variant(JSONB(), "postgresql")


class Base(DeclarativeBase):
    """Shared declarative base for core backend tables."""


_engine: AsyncEngine | None = None
_session_factory: async_sessionmaker[AsyncSession] | None = None
_engine_url: str | None = None


def create_async_engine_for_url(url: str) -> AsyncEngine:
    """Create an async SQLAlchemy engine suited to the target dialect."""
    if url.startswith("sqlite"):
        engine = create_async_engine(url, future=True)

        @event.listens_for(engine.sync_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        return engine
    return create_async_engine(url, future=True, pool_pre_ping=True)


def get_engine() -> AsyncEngine:
    global _engine, _session_factory, _engine_url
    url = get_settings().database_url
    if _engine is None or _engine_url != url:
        if _engine is not None:
            _engine.sync_engine.dispose()
        _engine = create_async_engine_for_url(url)
        _session_factory = async_sessionmaker(_engine, expire_on_commit=False)
        _engine_url = url
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    get_engine()
    assert _session_factory is not None
    return _session_factory


def reset_db_state() -> None:
    """Dispose and clear cached DB engine/session factory (useful in tests)."""
    global _engine, _session_factory, _engine_url
    if _engine is not None:
        _engine.sync_engine.dispose()
    _engine = None
    _session_factory = None
    _engine_url = None


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding an async database session."""
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def check_db_health(db: AsyncSession) -> bool:
    """Execute lightweight SELECT 1 probe against the active DB connection."""
    result = await db.execute(text("SELECT 1"))
    return result.scalar_one() == 1
