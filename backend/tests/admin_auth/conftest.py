from __future__ import annotations

import sys
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.core.database import get_db  # noqa: E402
from app.core.db_models import Base, RagBase  # noqa: E402
from app.core.rate_limit import InMemoryRateLimiter  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.rag_assistant.deps import get_rag_db  # noqa: E402


@pytest_asyncio.fixture
async def auth_db_env(tmp_path: Path):
    db_file = tmp_path / "auth_test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(RagBase.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield engine, session_factory
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def make_auth_app(auth_db_env):
    _, session_factory = auth_db_env
    created_clients: list[AsyncClient] = []

    def _build(
        *,
        admin_jwt_secret: str = "test-admin-jwt-secret-at-least-32-bytes",
        access_expire_minutes: int = 15,
        refresh_expire_days: int = 7,
        cookie_secure: bool = False,
        cors_origins: list[str] | None = None,
    ) -> tuple[FastAPI, Settings, async_sessionmaker[AsyncSession]]:
        settings = Settings(
            database_url="sqlite+aiosqlite:///:memory:",
            rate_limit_enabled=False,
            cors_origins=cors_origins or ["http://localhost:5173"],
            admin_jwt_secret=admin_jwt_secret,
            admin_access_token_expire_minutes=access_expire_minutes,
            admin_refresh_token_expire_days=refresh_expire_days,
            admin_refresh_cookie_secure=cookie_secure,
            admin_refresh_cookie_samesite="lax",
            admin_refresh_cookie_path="/api/v1/admin/auth",
        )
        app = create_app(settings, rate_limiter=InMemoryRateLimiter(max_requests=100))

        async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
            async with session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_rag_db] = _override_get_db
        return app, settings, session_factory

    def _new_client(app: FastAPI) -> AsyncClient:
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver")
        created_clients.append(client)
        return client

    try:
        yield _build, _new_client
    finally:
        for client in created_clients:
            await client.aclose()
