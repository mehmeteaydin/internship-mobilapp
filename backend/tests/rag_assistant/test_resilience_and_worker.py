from __future__ import annotations

import asyncio
from pathlib import Path

import httpx
import pytest
from sqlalchemy.exc import OperationalError

from app.core.errors import ApiError
from app.modules.rag_assistant.guardrails import detect_source_conflicts
from app.modules.rag_assistant.reindex_worker import RagReindexWorker
from app.modules.rag_assistant.service import _call_optional_llm
from app.modules.rag_assistant.url_sync import ERCIYES_SSS_URL, fetch_official_html
from tests.rag_assistant.conftest import seed_official_sources_and_index


@pytest.mark.asyncio
async def test_optional_llm_escapes_xml_attributes_and_returns_content(monkeypatch) -> None:
    captured: dict = {}

    class _FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"choices": [{"message": {"content": "  Özet yanıt  "}}]}

    class _FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> _FakeClient:
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def post(self, url: str, headers: dict, json: dict) -> _FakeResponse:
            captured["url"] = url
            captured["json"] = json
            return _FakeResponse()

    monkeypatch.setenv("RAG_LLM_API_URL", "https://llm.example.test/v1/chat/completions")
    monkeypatch.setenv("RAG_LLM_API_KEY", "sk-test-secret-123456")
    monkeypatch.setattr("app.modules.rag_assistant.service.httpx.AsyncClient", _FakeClient)

    result = await _call_optional_llm(
        "Uzaktan staj?",
        [
            {
                "source_title": 'Başlık "enjekte" <tag>',
                "article_no": 'SSS-43" & <x>',
                "priority": 3,
                "content": "Evet, uzaktan staj kabul edilir.",
            }
        ],
    )
    assert result == "Özet yanıt"
    user_msg = captured["json"]["messages"][1]["content"]
    assert 'title="Başlık &quot;enjekte&quot; &lt;tag&gt;"' in user_msg
    assert 'article="SSS-43&quot; &amp; &lt;x&gt;"' in user_msg


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "exc",
    [
        httpx.TimeoutException("llm timed out"),
        httpx.HTTPStatusError(
            "server error",
            request=httpx.Request("POST", "https://llm.example.test/v1/chat"),
            response=httpx.Response(500),
        ),
    ],
)
async def test_ask_assistant_falls_back_when_optional_llm_fails(
    rag_db_env, client, monkeypatch, exc: Exception
) -> None:
    _, session_factory = rag_db_env
    await seed_official_sources_and_index(session_factory)

    class _FailingClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> _FailingClient:
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def post(self, *args, **kwargs) -> None:
            raise exc

    monkeypatch.setenv("RAG_LLM_API_URL", "https://llm.example.test/v1/chat")
    monkeypatch.setenv("RAG_LLM_API_KEY", "sk-test-secret-123456")
    monkeypatch.setattr("app.modules.rag_assistant.service.httpx.AsyncClient", _FailingClient)

    resp = await client.post(
        "/api/v1/assistant/ask",
        json={"question": "Uzaktan remote staj yapabilir miyim?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ANSWERED"
    assert body["citations"][0]["article_no"] == "SSS-43"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "exc, expected_status, expected_code",
    [
        (httpx.TimeoutException("timed out"), 504, "RAG_SYNC_UPSTREAM_TIMEOUT"),
        (
            httpx.HTTPStatusError(
                "bad gateway",
                request=httpx.Request("GET", ERCIYES_SSS_URL),
                response=httpx.Response(503),
            ),
            502,
            "RAG_SYNC_UPSTREAM_ERROR",
        ),
        (httpx.ConnectError("connection refused"), 502, "RAG_SYNC_UPSTREAM_UNAVAILABLE"),
    ],
)
async def test_fetch_official_html_maps_upstream_errors_to_api_error(
    monkeypatch, exc: Exception, expected_status: int, expected_code: str
) -> None:
    class _FailingGetClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> _FailingGetClient:
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def get(self, *args, **kwargs) -> None:
            raise exc

    monkeypatch.setattr("app.modules.rag_assistant.url_sync.httpx.AsyncClient", _FailingGetClient)

    with pytest.raises(ApiError) as err_info:
        await fetch_official_html(ERCIYES_SSS_URL)
    assert err_info.value.status_code == expected_status
    assert err_info.value.code == expected_code


def test_detect_source_conflicts_uses_software_engineering_department_name() -> None:
    sat_conflict = detect_source_conflicts(
        "Cumartesi günleri staj iş günü sayılır mı?",
        [
            {"source_id": "s1", "chunk_id": "c1", "content": "Cumartesi günleri sayılabilir."},
            {"source_id": "s2", "chunk_id": "c2", "content": "Cumartesi için ön onay gerekir."},
        ],
    )
    assert sat_conflict.conflict_detected is True
    assert sat_conflict.conflict_summary is not None
    assert "Yazılım Mühendisliği Bölümü" in sat_conflict.conflict_summary
    assert "Bilgisayar Mühendisliği Bölümü" not in sat_conflict.conflict_summary

    book_conflict = detect_source_conflicts(
        "Staj defteri teslim süresi kaç gün?",
        [
            {"source_id": "s1", "chunk_id": "c1", "content": "Defter teslim süresi 15 iş günüdür."},
            {"source_id": "s2", "chunk_id": "c2", "content": "Defter teslim süresi 10 iş günüdür."},
        ],
    )
    assert book_conflict.conflict_detected is True
    assert book_conflict.conflict_summary is not None
    assert "Yazılım Mühendisliği Bölümü" in book_conflict.conflict_summary
    assert "Bilgisayar Mühendisliği Bölümü" not in book_conflict.conflict_summary


@pytest.mark.asyncio
async def test_worker_writes_heartbeat_and_waits_gracefully_for_missing_tables(
    rag_db_env, tmp_path: Path, caplog
) -> None:
    _, session_factory = rag_db_env
    hb_file = tmp_path / "worker_hb"
    worker = RagReindexWorker(
        session_factory=session_factory,
        worker_id="hb-test-worker",
        heartbeat_file=hb_file,
    )

    calls = 0

    async def _fake_run_once() -> bool:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise OperationalError("SELECT 1", {}, Exception("no such table: rag_reindex_jobs"))
        if calls == 2:
            return False
        raise asyncio.CancelledError

    worker.run_once = _fake_run_once  # type: ignore[method-assign]
    with caplog.at_level("WARNING"):
        with pytest.raises(asyncio.CancelledError):
            await worker.run_forever(poll_interval_seconds=0.01)

    assert calls == 3
    assert hb_file.is_file()
    assert hb_file.read_text(encoding="utf-8").strip()
    assert "waiting for database migrations" in caplog.text
