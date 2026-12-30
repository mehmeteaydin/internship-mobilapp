from __future__ import annotations

import os
import uuid
from collections.abc import AsyncGenerator
from datetime import datetime, timezone

import pytest
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import Float
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from alembic import command as alembic_command
from app.modules.rag_assistant.chunking import compute_sha256
from app.modules.rag_assistant.deps import get_current_admin_identity, get_rag_db
from app.modules.rag_assistant.embeddings import (
    DeterministicSemanticEmbedder,
    HttpZeroRetentionEmbedder,
    describe_embedder,
)
from app.modules.rag_assistant.models import RagReindexJob, RagSource
from app.modules.rag_assistant.reindex_worker import RagReindexWorker
from app.modules.rag_assistant.repository import build_pgvector_search_stmt
from app.modules.rag_assistant.router import router as rag_router
from app.modules.rag_assistant.service import RagService
from tests.rag_assistant.conftest import BACKEND_DIR, seed_official_sources_and_index


def test_build_pgvector_search_stmt_compiles_with_cosine_distance_and_limit() -> None:
    vec = [0.01] * 384
    stmt = build_pgvector_search_stmt(vec, limit=16)
    compiled = stmt.compile(dialect=postgresql.dialect())
    sql = str(compiled)

    assert "<=>" in sql
    assert "VECTOR(384)" in sql
    assert "ORDER BY cosine_distance ASC" in sql
    assert "LIMIT" in sql
    assert "rag_documents.is_active IS true" in sql
    assert "rag_sources.archived_at IS NULL" in sql


def test_build_pgvector_search_stmt_cosine_distance_result_type_is_float() -> None:
    stmt = build_pgvector_search_stmt([0.01] * 384, limit=8)
    distance_col = stmt.selected_columns["cosine_distance"]

    assert isinstance(distance_col.type, Float)
    processor = distance_col.type.result_processor(postgresql.dialect(), None)
    if processor is not None:
        assert processor(0.25) == pytest.approx(0.25)


@pytest.mark.asyncio
@pytest.mark.skipif(not os.getenv("TEST_POSTGRES_URL"), reason="TEST_POSTGRES_URL is not set")
async def test_pgvector_assistant_ask_end_to_end_on_postgres() -> None:
    raw_url = os.environ["TEST_POSTGRES_URL"].strip()
    if raw_url.startswith("postgres://"):
        pg_url = "postgresql+asyncpg://" + raw_url[len("postgres://") :]
    elif raw_url.startswith("postgresql://"):
        pg_url = "postgresql+asyncpg://" + raw_url[len("postgresql://") :]
    else:
        pg_url = raw_url

    engine = create_async_engine(pg_url, future=True)
    source_id = f"pg-e01-{uuid.uuid4().hex[:8]}"
    job_id = f"pg-e01-job-{uuid.uuid4().hex[:8]}"
    raw_content = (
        "# Staj SSS\n\n"
        "## SSS-01 — Zorunlu staj süresi kaç iş günüdür?\n"
        "Yazılım Mühendisliği bölümünde zorunlu staj süresi her staj için 20 iş günüdür.\n"
    )

    try:
        alembic_cfg = Config()
        alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
        alembic_cfg.set_main_option("prepend_sys_path", str(BACKEND_DIR))
        async with engine.begin() as conn:
            def _run_upgrade(sync_conn) -> None:
                alembic_cfg.attributes["connection"] = sync_conn
                alembic_command.upgrade(alembic_cfg, "head")

            await conn.run_sync(_run_upgrade)

        session_factory = async_sessionmaker(engine, expire_on_commit=False)

        async with session_factory() as session:
            session.add(
                RagSource(
                    id=source_id,
                    source_title="Erciyes Üniversitesi Yazılım Mühendisliği Staj SSS (PG Test)",
                    source_url="https://ym.erciyes.edu.tr/tr/staj-sss",
                    source_type="FAQ",
                    priority=3,
                    published_at=datetime.now(timezone.utc),
                    source_version="2026.12",
                    content_hash=compute_sha256(raw_content),
                    raw_content=raw_content,
                    status="ACTIVE",
                    uploaded_by="pg-test@erciyes.edu.tr",
                )
            )
            session.add(
                RagReindexJob(
                    id=job_id,
                    status="QUEUED",
                    requested_by="pg-test@erciyes.edu.tr",
                    source_scope_json={"scope": "SELECTED", "source_ids": [source_id]},
                    total_items=1,
                )
            )
            await session.commit()

        worker = RagReindexWorker(session_factory=session_factory, worker_id="pg-e01-worker")
        for _ in range(5):
            await worker.run_once()
            async with session_factory() as check_session:
                job = await check_session.get(RagReindexJob, job_id)
                if job is not None and job.status == "SUCCEEDED":
                    break
        else:
            pytest.fail(f"Reindex job {job_id} did not reach SUCCEEDED status")

        app = FastAPI()
        app.include_router(rag_router)

        async def _override_db() -> AsyncGenerator[AsyncSession, None]:
            async with session_factory() as session:
                yield session

        async def _override_admin() -> str:
            return "pg-test@erciyes.edu.tr"

        app.dependency_overrides[get_rag_db] = _override_db
        app.dependency_overrides[get_current_admin_identity] = _override_admin

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
            faq_resp = await ac.post(
                "/api/v1/assistant/ask",
                json={"question": "Zorunlu staj süresi kaç iş günüdür?"},
            )
            assert faq_resp.status_code == 200
            faq_data = faq_resp.json()
            assert faq_data["status"] == "ANSWERED"
            assert len(faq_data["citations"]) >= 1
            assert "20 iş günü" in faq_data["answer"]

            oos_resp = await ac.post(
                "/api/v1/assistant/ask",
                json={"question": "pizza tarifi verir misin"},
            )
            assert oos_resp.status_code == 200
            oos_data = oos_resp.json()
            assert oos_data["status"] == "OUT_OF_SCOPE"
            assert oos_data["citations"] == []
    finally:
        cleanup_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with cleanup_factory() as session:
            job = await session.get(RagReindexJob, job_id)
            if job is not None:
                await session.delete(job)
            src = await session.get(RagSource, source_id)
            if src is not None:
                await session.delete(src)
            await session.commit()
        await engine.dispose()


def test_describe_embedder_returns_stable_fingerprints() -> None:
    det = describe_embedder(DeterministicSemanticEmbedder())
    assert det["backend"] == "deterministic"
    assert det["dimensions"] == 384
    assert det["fingerprint"] == "deterministic:turkish-stem-synonym-blake2b-v2:384"

    http_emb = describe_embedder(
        HttpZeroRetentionEmbedder("https://api.example/embeddings", "sk-dummy", model="text-embedding-3-small")
    )
    assert http_emb["backend"] == "http"
    assert http_emb["model"] == "text-embedding-3-small"
    assert http_emb["fingerprint"] == "http:text-embedding-3-small:384"


@pytest.mark.asyncio
async def test_worker_records_embedder_and_service_warns_on_drift(rag_db_env, caplog) -> None:
    _, session_factory = rag_db_env
    await seed_official_sources_and_index(session_factory)

    async with session_factory() as session:
        job = await session.get(RagReindexJob, "seed-job-1")
        assert job is not None
        assert job.status == "SUCCEEDED"
        assert isinstance(job.result_summary, dict)
        assert job.result_summary["embedder"]["backend"] == "deterministic"
        assert job.result_summary["embedder"]["dimensions"] == 384

        # Simulate drift between indexed embedder and active query embedder
        job.result_summary = {
            **job.result_summary,
            "embedder": {
                "backend": "fastembed",
                "model": "intfloat/multilingual-e5-small",
                "dimensions": 384,
                "fingerprint": "fastembed:intfloat/multilingual-e5-small:384",
            },
        }
        await session.commit()

        svc = RagService(session)
        with caplog.at_level("WARNING"):
            resp = await svc.ask_assistant("Uzaktan remote staj yapabilir miyim?")
        assert resp.status == "ANSWERED"
        assert "RAG embedder drift detected" in caplog.text
