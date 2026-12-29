from __future__ import annotations

import httpx
import pytest
from fastapi import HTTPException

from app.core.errors import ApiError
from app.modules.rag_assistant.chunking import chunk_source_markdown
from app.modules.rag_assistant.reindex_worker import RagReindexWorker
from app.modules.rag_assistant.schemas import RagUrlSyncRequest
from app.modules.rag_assistant.service import RagService
from app.modules.rag_assistant.url_sync import (
    ERCIYES_ILKELERI_URL,
    ERCIYES_SSS_URL,
    fetch_official_html,
    parse_erciyes_sss_html,
    parse_erciyes_staj_ilkeleri_html,
    validate_allowed_sync_url,
)

SAMPLE_SSS_HTML = """
<html><body>
<div id="content-size">
  <p><strong>YAZILIM MÜHENDİSLİĞİ BÖLÜMÜ STAJ İLE İLGİLİ SIKÇA SORULAN SORULAR</strong></p>
  <p><strong>1) Mailde kendimi tanıtırken hangi bilgileri yazmalıyım?</strong></p>
  <p>Mail yazarken öğrenciler öncelikle ad-soyad, öğrenci numarası, sınıfı ya da mezun durumda olup olmadığını belirterek maile başlamalıdır.</p>
  <p><strong>43) Uzaktan (remote) staj yapabilir miyim?</strong></p>
  <p>Evet, bölümümüzde uzaktan (remote) staj kabul edilmektedir.</p>
  <p><strong>49) Şehir dışında yaşıyorum, staj defterimi nasıl teslim etmeliyim?</strong></p>
  <p>Staj defterleri imza tutanağına ıslak imza atılarak bölüm sekreterliğine teslim edilmelidir veya kargo ile gönderilebilir.</p>
</div>
</body></html>
"""

SAMPLE_ILKELERI_HTML = """
<html><body>
<div id="content-size">
  <p>ERCİYES ÜNİVERSİTESİ</p>
  <p>YAZILIM MÜHENDİSLİĞİ BÖLÜMÜ</p>
  <p>STAJ UYGULAMA İLKELERİ</p>
  <p>Bölümümüzde her biri 20 iş günü olmak üzere toplam 40 iş günü staj zorunludur.</p>
  <p>1. STAJ ÖNCESİ YAPILACAK İŞLEMLER</p>
  <p>Başvurular obisis üzerinden yapılır ve staj başlamadan en az 10 gün önce ymstaj@erciyes.edu.tr adresine gönderilir.</p>
  <p>13. YURT DIŞINDA STAJ</p>
  <p>Yurtdışında staj yapacak öğrenciler Mesuliyet, Kaza ve Sağlık sigortalarını yaptırmalıdır.</p>
</div>
</body></html>
"""


def test_parse_erciyes_sss_and_ilkeleri_html_extracts_clean_chunks() -> None:
    sss = parse_erciyes_sss_html(SAMPLE_SSS_HTML)
    assert sss.item_count == 3
    chunks = chunk_source_markdown("src-erciyes-ym-sss", sss.markdown)
    assert [c.article_no for c in chunks] == ["SSS-01", "SSS-43", "SSS-49"]
    assert "uzaktan (remote)" in chunks[1].content

    ilkeler = parse_erciyes_staj_ilkeleri_html(SAMPLE_ILKELERI_HTML)
    assert ilkeler.item_count == 3  # İlke 0 + İlke 1 + İlke 13
    ilke_chunks = chunk_source_markdown("src-erciyes-ym-ilkeleri", ilkeler.markdown)
    assert [c.article_no for c in ilke_chunks] == ["İlke 0", "İlke 1", "İlke 13"]


def test_sync_url_rejects_non_erciyes_hosts() -> None:
    assert validate_allowed_sync_url(ERCIYES_SSS_URL) == ERCIYES_SSS_URL
    assert validate_allowed_sync_url(ERCIYES_ILKELERI_URL) == ERCIYES_ILKELERI_URL

    with pytest.raises(Exception) as exc_info:
        validate_allowed_sync_url("https://evil.example.com/tr/staj-sss")
    assert getattr(exc_info.value, "status_code", None) == 400


@pytest.mark.asyncio
async def test_sync_url_end_to_end_idempotent_and_answers_verbatim_faq(rag_db_env, client, monkeypatch) -> None:
    _, session_factory = rag_db_env

    async def _fake_fetch(url: str) -> str:
        if "staj-ilkeleri" in url:
            return SAMPLE_ILKELERI_HTML
        return SAMPLE_SSS_HTML

    monkeypatch.setattr("app.modules.rag_assistant.service.fetch_official_html", _fake_fetch)

    async with session_factory() as session:
        svc = RagService(session)
        first = await svc.sync_from_official_url(
            RagUrlSyncRequest(preset="staj_sss", auto_reindex=True),
            admin_id="komisyon.admin@univ.edu.tr",
            html_fetcher=_fake_fetch,
        )
        assert first.changed is True
        assert first.parsed_items == 3
        assert first.reindex_job is not None
        assert first.reindex_job.status == "QUEUED"

        # Second sync with unchanged page returns changed=False and does not queue duplicate work
        second = await svc.sync_from_official_url(
            RagUrlSyncRequest(preset="staj_sss", auto_reindex=True),
            admin_id="komisyon.admin@univ.edu.tr",
            html_fetcher=_fake_fetch,
        )
        assert second.changed is False
        assert second.reindex_job is None

    # Worker indexes the synced Erciyes SSS source
    worker = RagReindexWorker(session_factory=session_factory, worker_id="sync-test-worker")
    assert await worker.run_once() is True

    # Paraphrased student question matches SSS-43 and returns the verbatim official FAQ answer
    ask_resp = await client.post(
        "/api/v1/assistant/ask",
        json={"question": "Evden remote çalışma şeklinde staj yapabilir miyim?"},
    )
    assert ask_resp.status_code == 200
    body = ask_resp.json()
    assert body["status"] == "ANSWERED"
    assert body["matched_question"] == "Uzaktan (remote) staj yapabilir miyim?"
    assert "Evet, bölümümüzde uzaktan (remote) staj kabul edilmektedir." in body["answer"]
    assert body["citations"][0]["article_no"] == "SSS-43"
    assert body["citations"][0]["source_url"] == ERCIYES_SSS_URL


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "redirect_target",
    [
        "http://127.0.0.1:8000/internal",
        "https://127.0.0.1/secret",
        "https://evil.example.com/phish",
    ],
)
async def test_fetch_official_html_rejects_redirect_to_loopback_and_foreign_host(
    monkeypatch, redirect_target: str
) -> None:
    requested_urls: list[str] = []
    follow_flags: list[bool] = []

    class _FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            follow_flags.append(bool(kwargs.get("follow_redirects")))

        async def __aenter__(self) -> _FakeClient:
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def get(self, url: str, headers: dict | None = None) -> httpx.Response:
            requested_urls.append(url)
            return httpx.Response(
                302,
                headers={"Location": redirect_target},
                request=httpx.Request("GET", url),
            )

    async def _fake_resolve(hostname: str, port: int) -> list[str]:
        return ["193.140.250.10"]

    monkeypatch.setattr("app.modules.rag_assistant.url_sync._resolve_host_ips", _fake_resolve, raising=False)
    monkeypatch.setattr("app.modules.rag_assistant.url_sync.httpx.AsyncClient", _FakeClient)

    with pytest.raises(HTTPException) as exc_info:
        await fetch_official_html(ERCIYES_SSS_URL)
    assert exc_info.value.status_code == 400
    assert exc_info.value.detail["code"] == "RAG_SYNC_REDIRECT_NOT_ALLOWED"
    assert requested_urls == [ERCIYES_SSS_URL]
    assert follow_flags == [False]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "resolved_ip",
    [
        "127.0.0.1",
        "10.0.0.5",
        "172.16.0.1",
        "192.168.1.10",
        "169.254.169.254",
        "::1",
        "::ffff:127.0.0.1",
    ],
)
async def test_fetch_official_html_rejects_private_and_local_resolved_ips(
    monkeypatch, resolved_ip: str
) -> None:
    requested_urls: list[str] = []

    class _TrackingClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> _TrackingClient:
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def get(self, url: str, headers: dict | None = None) -> httpx.Response:
            requested_urls.append(url)
            return httpx.Response(200, text=SAMPLE_SSS_HTML, request=httpx.Request("GET", url))

    async def _fake_resolve(hostname: str, port: int) -> list[str]:
        return [resolved_ip]

    monkeypatch.setattr("app.modules.rag_assistant.url_sync._resolve_host_ips", _fake_resolve, raising=False)
    monkeypatch.setattr("app.modules.rag_assistant.url_sync.httpx.AsyncClient", _TrackingClient)

    with pytest.raises(HTTPException) as exc_info:
        await fetch_official_html(ERCIYES_SSS_URL)
    assert exc_info.value.status_code == 400
    assert exc_info.value.detail["code"] == "RAG_SYNC_PRIVATE_IP_NOT_ALLOWED"
    assert requested_urls == []


@pytest.mark.asyncio
async def test_fetch_official_html_follows_allowed_same_host_redirect(monkeypatch) -> None:
    requested_urls: list[str] = []
    follow_flags: list[bool] = []

    class _RedirectClient:
        def __init__(self, *args, **kwargs) -> None:
            follow_flags.append(bool(kwargs.get("follow_redirects")))

        async def __aenter__(self) -> _RedirectClient:
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def get(self, url: str, headers: dict | None = None) -> httpx.Response:
            requested_urls.append(url)
            if url == ERCIYES_SSS_URL:
                return httpx.Response(
                    302,
                    headers={"Location": "/tr/staj-sss-guncel"},
                    request=httpx.Request("GET", url),
                )
            return httpx.Response(200, text=SAMPLE_SSS_HTML, request=httpx.Request("GET", url))

    async def _fake_resolve(hostname: str, port: int) -> list[str]:
        return ["193.140.250.10"]

    monkeypatch.setattr("app.modules.rag_assistant.url_sync._resolve_host_ips", _fake_resolve, raising=False)
    monkeypatch.setattr("app.modules.rag_assistant.url_sync.httpx.AsyncClient", _RedirectClient)

    html = await fetch_official_html(ERCIYES_SSS_URL)
    assert html == SAMPLE_SSS_HTML
    assert follow_flags == [False]
    assert requested_urls == [ERCIYES_SSS_URL, "https://ym.erciyes.edu.tr/tr/staj-sss-guncel"]


@pytest.mark.asyncio
async def test_fetch_official_html_rejects_excessive_redirects(monkeypatch) -> None:
    class _LoopClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> _LoopClient:
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def get(self, url: str, headers: dict | None = None) -> httpx.Response:
            return httpx.Response(
                302,
                headers={"Location": "/tr/staj-sss"},
                request=httpx.Request("GET", url),
            )

    async def _fake_resolve(hostname: str, port: int) -> list[str]:
        return ["193.140.250.10"]

    monkeypatch.setattr("app.modules.rag_assistant.url_sync._resolve_host_ips", _fake_resolve, raising=False)
    monkeypatch.setattr("app.modules.rag_assistant.url_sync.httpx.AsyncClient", _LoopClient)

    with pytest.raises(ApiError) as err_info:
        await fetch_official_html(ERCIYES_SSS_URL)
    assert err_info.value.status_code == 502
    assert err_info.value.code == "RAG_SYNC_TOO_MANY_REDIRECTS"
