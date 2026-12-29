from __future__ import annotations

import sys
from collections.abc import AsyncGenerator, Callable
from pathlib import Path

import pytest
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
async def core_db_env(tmp_path: Path):
    db_file = tmp_path / "core_test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(RagBase.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        yield engine, session_factory
    finally:
        await engine.dispose()


def build_test_app(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    rate_limit_enabled: bool = False,
    max_requests: int = 60,
    public_get_max_requests: int | None = None,
    admin_max_requests: int = 120,
    login_max_requests: int = 10,
    trusted_proxy_ips: list[str] | None = None,
    clock: Callable[[], float] | None = None,
    cors_origins: list[str] | None = None,
) -> tuple[FastAPI, InMemoryRateLimiter]:
    effective_public_get = public_get_max_requests if public_get_max_requests is not None else 300
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        rate_limit_enabled=rate_limit_enabled,
        rate_limit_requests_per_minute=max_requests,
        rate_limit_public_get_requests_per_minute=effective_public_get,
        admin_rate_limit_requests_per_minute=admin_max_requests,
        login_rate_limit_requests_per_minute=login_max_requests,
        trusted_proxy_ips=trusted_proxy_ips or [],
        cors_origins=cors_origins or ["http://localhost:5173", "http://127.0.0.1:5173"],
    )
    limiter = InMemoryRateLimiter(max_requests=max_requests, window_seconds=60, clock=clock)
    public_get_limiter = InMemoryRateLimiter(max_requests=effective_public_get, window_seconds=60, clock=clock)
    admin_limiter = InMemoryRateLimiter(max_requests=admin_max_requests, window_seconds=60, clock=clock)
    login_limiter = InMemoryRateLimiter(max_requests=login_max_requests, window_seconds=60, clock=clock)
    app = create_app(
        settings,
        rate_limiter=limiter,
        public_get_rate_limiter=public_get_limiter,
        admin_rate_limiter=admin_limiter,
        login_rate_limiter=login_limiter,
    )

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_rag_db] = _override_get_db
    return app, limiter


@pytest_asyncio.fixture
async def make_client(core_db_env):
    _, session_factory = core_db_env
    created_clients: list[AsyncClient] = []

    async def _factory(
        *,
        rate_limit_enabled: bool = False,
        max_requests: int = 60,
        public_get_max_requests: int | None = None,
        admin_max_requests: int = 120,
        login_max_requests: int = 10,
        trusted_proxy_ips: list[str] | None = None,
        clock: Callable[[], float] | None = None,
        raise_app_exceptions: bool = True,
        cors_origins: list[str] | None = None,
        extra_routes: Callable[[FastAPI], None] | None = None,
    ) -> tuple[AsyncClient, FastAPI, InMemoryRateLimiter]:
        app, limiter = build_test_app(
            session_factory,
            rate_limit_enabled=rate_limit_enabled,
            max_requests=max_requests,
            public_get_max_requests=public_get_max_requests,
            admin_max_requests=admin_max_requests,
            login_max_requests=login_max_requests,
            trusted_proxy_ips=trusted_proxy_ips,
            clock=clock,
            cors_origins=cors_origins,
        )
        if extra_routes is not None:
            extra_routes(app)
        transport = ASGITransport(app=app, raise_app_exceptions=raise_app_exceptions)
        client = AsyncClient(transport=transport, base_url="http://testserver")
        created_clients.append(client)
        return client, app, limiter

    try:
        yield _factory
    finally:
        for client in created_clients:
            await client.aclose()


@pytest_asyncio.fixture
async def client(make_client) -> AsyncGenerator[AsyncClient, None]:
    ac, _, _ = await make_client()
    yield ac
