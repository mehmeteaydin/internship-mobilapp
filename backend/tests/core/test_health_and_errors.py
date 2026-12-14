from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.core.errors import ApiError
from app.modules.rag_assistant.models import RagReindexJob


@pytest.mark.asyncio
async def test_health_ok_and_request_id_propagation(core_db_env, make_client) -> None:
    _, session_factory = core_db_env
    hb_time = datetime(2026, 11, 27, 20, 0, 0, tzinfo=timezone.utc)
    async with session_factory() as session:
        session.add(
            RagReindexJob(
                id="job-health-1",
                status="RUNNING",
                requested_by="admin@univ.edu.tr",
                source_scope_json={"scope": "ALL_ACTIVE"},
                heartbeat_at=hb_time,
            )
        )
        await session.commit()

    client, _, _ = await make_client()

    # Auto-generated X-Request-ID
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.headers.get("X-Request-ID")
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["rag_worker"]["status"] == "running"
    assert body["rag_worker"]["active_jobs"] == 1
    assert body["rag_worker"]["last_heartbeat_at"] is not None

    # Echoes valid caller-supplied X-Request-ID
    custom_id = "req-trace-12345"
    resp_echo = await client.get("/health", headers={"X-Request-ID": custom_id})
    assert resp_echo.status_code == 200
    assert resp_echo.headers["X-Request-ID"] == custom_id

    # Invalid X-Request-ID (unsafe chars) is replaced
    resp_bad = await client.get("/health", headers={"X-Request-ID": "bad id with spaces\n"})
    assert resp_bad.status_code == 200
    assert resp_bad.headers["X-Request-ID"] != "bad id with spaces\n"


@pytest.mark.asyncio
async def test_health_returns_503_when_db_fails(make_client, monkeypatch: pytest.MonkeyPatch) -> None:
    async def _broken_health(_db):
        raise RuntimeError("db connection lost")

    monkeypatch.setattr("app.main.check_db_health", _broken_health)
    client, _, _ = await make_client()
    resp = await client.get("/health")
    assert resp.status_code == 503
    body = resp.json()
    assert body["status"] == "degraded"
    assert body["database"] == "error"
    assert body["rag_worker"]["status"] == "unknown"


@pytest.mark.asyncio
async def test_standard_error_envelopes_for_api_http_validation_and_500(make_client) -> None:
    class _LoginPayload(BaseModel):
        email: str
        password: str
        count: int

    def _register_routes(app: FastAPI) -> None:
        @app.get("/_test/api-error")
        async def _api_error():
            raise ApiError(
                status_code=409,
                code="RULE_VERSION_CHANGED",
                message="Staj kuralları güncellendi.",
                details={"expected": "v3.1.0"},
            )

        @app.get("/_test/http-dict")
        async def _http_dict():
            raise HTTPException(
                status_code=403,
                detail={"code": "PERIOD_NOT_AUTHORIZED", "message": "Yetkisiz dönem."},
            )

        @app.get("/_test/http-str")
        async def _http_str():
            raise HTTPException(status_code=404, detail="Kayıt bulunamadı.")

        @app.post("/_test/validate")
        async def _validate(payload: _LoginPayload):
            return {"ok": True}

        @app.get("/_test/boom")
        async def _boom():
            raise RuntimeError("super-secret-db-password-leak")

    client, _, _ = await make_client(raise_app_exceptions=False, extra_routes=_register_routes)

    r1 = await client.get("/_test/api-error", headers={"X-Request-ID": "trace-api-err"})
    assert r1.status_code == 409
    assert r1.json() == {
        "code": "RULE_VERSION_CHANGED",
        "message": "Staj kuralları güncellendi.",
        "details": {"expected": "v3.1.0"},
        "request_id": "trace-api-err",
    }

    r2 = await client.get("/_test/http-dict", headers={"X-Request-ID": "trace-http-dict"})
    assert r2.status_code == 403
    assert r2.json() == {
        "code": "PERIOD_NOT_AUTHORIZED",
        "message": "Yetkisiz dönem.",
        "request_id": "trace-http-dict",
    }

    r3 = await client.get("/_test/http-str")
    assert r3.status_code == 404
    b3 = r3.json()
    assert b3["code"] == "HTTP_404"
    assert b3["message"] == "Kayıt bulunamadı."
    assert b3["request_id"] == r3.headers["X-Request-ID"]

    # 422 validation error must NOT echo back submitted password/input
    r4 = await client.post(
        "/_test/validate",
        json={"email": "admin@univ.edu.tr", "password": "MyUltraSecretPassword123!", "count": "not-an-int"},
    )
    assert r4.status_code == 422
    b4 = r4.json()
    assert b4["code"] == "VALIDATION_ERROR"
    assert "errors" in b4["details"]
    assert "MyUltraSecretPassword123!" not in r4.text
    for err_item in b4["details"]["errors"]:
        assert "input" not in err_item

    # Unhandled 500 must NOT leak exception details or traceback
    r5 = await client.get("/_test/boom", headers={"X-Request-ID": "trace-boom"})
    assert r5.status_code == 500
    b5 = r5.json()
    assert b5["code"] == "INTERNAL_SERVER_ERROR"
    assert b5["request_id"] == "trace-boom"
    assert r5.headers["X-Request-ID"] == "trace-boom"
    assert "super-secret-db-password-leak" not in r5.text
    assert "Traceback" not in r5.text


@pytest.mark.asyncio
async def test_cors_preflight_allows_admin_web_origin(make_client) -> None:
    client, _, _ = await make_client()
    resp = await client.options(
        "/api/v1/admin/rag/sources",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization,Content-Type",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert resp.headers.get("access-control-allow-credentials") == "true"
