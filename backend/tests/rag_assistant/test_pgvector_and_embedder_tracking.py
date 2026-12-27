from __future__ import annotations

import pytest
from sqlalchemy.dialects import postgresql

from app.modules.rag_assistant.embeddings import (
    DeterministicSemanticEmbedder,
    HttpZeroRetentionEmbedder,
    describe_embedder,
)
from app.modules.rag_assistant.models import RagReindexJob
from app.modules.rag_assistant.repository import build_pgvector_search_stmt
from app.modules.rag_assistant.service import RagService
from tests.rag_assistant.conftest import seed_official_sources_and_index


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


def test_describe_embedder_returns_stable_fingerprints() -> None:
    det = describe_embedder(DeterministicSemanticEmbedder())
    assert det["backend"] == "deterministic"
    assert det["dimensions"] == 384
    assert det["fingerprint"] == "deterministic:turkish-stem-synonym-blake2b-v1:384"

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
