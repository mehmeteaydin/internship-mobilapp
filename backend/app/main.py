from __future__ import annotations

import asyncio
import contextlib
import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import Settings, get_settings
from app.core.database import (
    check_db_health,
    create_async_engine_for_url,
    get_db,
    get_session_factory,
)
from app.core.errors import register_exception_handlers
from app.core.logging import RequestIdMiddleware, configure_logging
from app.core.rate_limit import InMemoryRateLimiter, RateLimitMiddleware
from app.modules.academic_calendar.router import router as calendar_router
from app.modules.admin_auth.router import router as admin_auth_router
from app.modules.doc_generator.router import router as doc_generator_router
from app.modules.rag_assistant.models import RagReindexJob
from app.modules.rag_assistant.reindex_worker import RagReindexWorker
from app.modules.rag_assistant.router import router as rag_router
from app.modules.rules_engine.router import router as rules_router
from app.modules.transcript_parser.router import router as transcript_router


def create_app(
    settings: Settings | None = None,
    *,
    rate_limiter: InMemoryRateLimiter | None = None,
    public_get_rate_limiter: InMemoryRateLimiter | None = None,
    admin_rate_limiter: InMemoryRateLimiter | None = None,
    login_rate_limiter: InMemoryRateLimiter | None = None,
) -> FastAPI:
    effective_settings = settings or get_settings()
    configure_logging(effective_settings.log_level)

    @asynccontextmanager
    async def _lifespan(_: FastAPI):
        worker_task: asyncio.Task[None] | None = None
        local_engine = None
        if effective_settings.rag_embedded_worker_enabled:
            if effective_settings.database_url == get_settings().database_url:
                session_factory = get_session_factory()
            else:
                local_engine = create_async_engine_for_url(effective_settings.database_url)
                session_factory = async_sessionmaker(local_engine, expire_on_commit=False)
            worker = RagReindexWorker(
                session_factory=session_factory,
                worker_id="embedded-api-worker",
            )
            worker_task = asyncio.create_task(
                worker.run_forever(
                    poll_interval_seconds=effective_settings.rag_embedded_worker_poll_seconds
                )
            )
        try:
            yield
        finally:
            if worker_task is not None:
                worker_task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await worker_task
            if local_engine is not None:
                await local_engine.dispose()

    app = FastAPI(
        title="Staj Yardımcısı API",
        version=effective_settings.app_version,
        lifespan=_lifespan,
    )
    app.state.settings = effective_settings

    if (
        effective_settings.app_env.strip().lower() == "production"
        and not effective_settings.trusted_proxy_ips
    ):
        logging.getLogger("app.core.rate_limit").warning(
            "TRUSTED_PROXY_IPS is empty in production; all proxied clients may share one rate-limit IP."
        )

    limiter = rate_limiter or InMemoryRateLimiter(
        max_requests=effective_settings.rate_limit_requests_per_minute,
        window_seconds=60,
    )
    public_get_limiter = public_get_rate_limiter or InMemoryRateLimiter(
        max_requests=effective_settings.rate_limit_public_get_requests_per_minute,
        window_seconds=60,
    )
    admin_limiter = admin_rate_limiter or InMemoryRateLimiter(
        max_requests=effective_settings.admin_rate_limit_requests_per_minute,
        window_seconds=60,
    )
    login_limiter = login_rate_limiter or InMemoryRateLimiter(
        max_requests=effective_settings.login_rate_limit_requests_per_minute,
        window_seconds=60,
    )

    # Starlette wraps middlewares in LIFO order:
    # RequestIdMiddleware executes first, then CORSMiddleware, then RateLimitMiddleware.
    app.add_middleware(
        RateLimitMiddleware,
        limiter=limiter,
        public_get_limiter=public_get_limiter,
        admin_limiter=admin_limiter,
        login_limiter=login_limiter,
        trusted_proxy_ips=effective_settings.trusted_proxy_ips,
        enabled=effective_settings.rate_limit_enabled,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=effective_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Document-Authorization"],
        expose_headers=["X-Request-ID", "Content-Disposition"],
    )
    app.add_middleware(RequestIdMiddleware)

    register_exception_handlers(app)

    @app.get("/health", tags=["operations"])
    async def health_check(db: AsyncSession = Depends(get_db)) -> JSONResponse:
        db_ok = False
        try:
            db_ok = await check_db_health(db)
        except Exception:  # noqa: BLE001
            db_ok = False

        rag_worker_info: dict[str, Any] = {
            "status": "unknown",
            "active_jobs": 0,
            "last_heartbeat_at": None,
        }

        if db_ok:
            try:
                active_stmt = select(func.count(RagReindexJob.id)).where(
                    RagReindexJob.status.in_(["QUEUED", "RUNNING"])
                )
                running_stmt = select(func.count(RagReindexJob.id)).where(
                    RagReindexJob.status == "RUNNING"
                )
                hb_stmt = select(func.max(RagReindexJob.heartbeat_at))

                active_jobs = int((await db.execute(active_stmt)).scalar_one() or 0)
                running_jobs = int((await db.execute(running_stmt)).scalar_one() or 0)
                last_hb = (await db.execute(hb_stmt)).scalar_one_or_none()

                worker_status = "idle"
                if running_jobs > 0:
                    worker_status = "running"
                elif active_jobs > 0:
                    worker_status = "queued"

                rag_worker_info = {
                    "status": worker_status,
                    "active_jobs": active_jobs,
                    "last_heartbeat_at": last_hb.isoformat() if last_hb is not None else None,
                }
            except SQLAlchemyError:
                rag_worker_info = {
                    "status": "uninitialized",
                    "active_jobs": 0,
                    "last_heartbeat_at": None,
                }

        payload = {
            "status": "ok" if db_ok else "degraded",
            "version": effective_settings.app_version,
            "database": "ok" if db_ok else "error",
            "rag_worker": rag_worker_info,
        }
        return JSONResponse(
            status_code=status.HTTP_200_OK if db_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload,
        )

    app.include_router(admin_auth_router)
    app.include_router(rules_router)
    app.include_router(transcript_router)
    app.include_router(calendar_router)
    app.include_router(doc_generator_router)
    app.include_router(rag_router)
    return app


app = create_app()
