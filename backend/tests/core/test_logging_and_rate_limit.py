from __future__ import annotations

import json
import logging

import pytest
from fastapi import FastAPI

from app.core.logging import SanitizingJsonFormatter, request_id_ctx, sanitize_log_text
from app.core.rate_limit import InMemoryRateLimiter


def test_sanitize_log_text_redacts_secrets_and_pii() -> None:
    raw = (
        'Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjMifQ.sig '
        'key=sk-proj-abc123456789 password=TopSecret99 '
        '{"password": "JsonPassword!", "api_key": "secret-val"} '
        "tc=12345678901"
    )
    cleaned = sanitize_log_text(raw)
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in cleaned
    assert "sk-proj-abc123456789" not in cleaned
    assert "TopSecret99" not in cleaned
    assert "JsonPassword!" not in cleaned
    assert "secret-val" not in cleaned
    assert "12345678901" not in cleaned
    assert "[REDACTED]" in cleaned


def test_sanitizing_json_formatter_outputs_valid_json_with_request_id() -> None:
    formatter = SanitizingJsonFormatter()
    token = request_id_ctx.set("req-log-42")
    try:
        try:
            raise ValueError("Failed with Bearer eyJhbGciOiJIUzI1NiJ9.payload.sig for 98765432109")
        except ValueError as exc:
            record = logging.LogRecord(
                name="app.test",
                level=logging.ERROR,
                pathname=__file__,
                lineno=40,
                msg="Login failed with password=SecretPass123",
                args=(),
                exc_info=(type(exc), exc, exc.__traceback__),
            )
            rendered = formatter.format(record)
    finally:
        request_id_ctx.reset(token)

    parsed = json.loads(rendered)
    assert parsed["request_id"] == "req-log-42"
    assert parsed["level"] == "ERROR"
    assert "SecretPass123" not in parsed["message"]
    assert "eyJhbGciOiJIUzI1NiJ9" not in parsed["exception"]
    assert "98765432109" not in parsed["exception"]


def test_in_memory_rate_limiter_sliding_window_resets_after_window() -> None:
    now = [100.0]
    limiter = InMemoryRateLimiter(max_requests=2, window_seconds=60, clock=lambda: now[0])

    r1 = limiter.check("10.0.0.1")
    r2 = limiter.check("10.0.0.1")
    r3 = limiter.check("10.0.0.1")
    assert r1.allowed is True and r1.remaining == 1
    assert r2.allowed is True and r2.remaining == 0
    assert r3.allowed is False and r3.retry_after == 60

    # Other key is independent
    other = limiter.check("10.0.0.2")
    assert other.allowed is True

    # Advance past window
    now[0] = 161.0
    r4 = limiter.check("10.0.0.1")
    assert r4.allowed is True
    assert r4.remaining == 1


@pytest.mark.asyncio
async def test_rate_limit_middleware_returns_429_and_exempts_health(make_client) -> None:
    now = [500.0]

    def _add_ping(app: FastAPI) -> None:
        @app.get("/_test/ping")
        async def _ping():
            return {"ok": True}

    client, _, _ = await make_client(
        rate_limit_enabled=True,
        max_requests=2,
        trusted_proxy_ips=["127.0.0.1"],
        clock=lambda: now[0],
        extra_routes=_add_ping,
    )

    headers = {"X-Forwarded-For": "203.0.113.10", "X-Request-ID": "rl-req-1"}
    ok1 = await client.get("/_test/ping", headers=headers)
    ok2 = await client.get("/_test/ping", headers=headers)
    assert ok1.status_code == 200
    assert ok1.headers["X-RateLimit-Limit"] == "2"
    assert ok1.headers["X-RateLimit-Remaining"] == "1"
    assert ok2.status_code == 200
    assert ok2.headers["X-RateLimit-Remaining"] == "0"

    blocked = await client.get("/_test/ping", headers=headers)
    assert blocked.status_code == 429
    assert blocked.headers["Retry-After"] == "60"
    assert blocked.headers["X-RateLimit-Limit"] == "2"
    assert blocked.headers["X-RateLimit-Remaining"] == "0"
    assert blocked.headers["X-Request-ID"] == "rl-req-1"
    body = blocked.json()
    assert body["code"] == "RATE_LIMIT_EXCEEDED"
    assert body["request_id"] == "rl-req-1"
    assert body["details"]["retry_after_seconds"] == 60

    # /health must remain exempt from rate limiting and carry security headers
    health_resp = await client.get("/health", headers=headers)
    assert health_resp.status_code == 200
    assert health_resp.headers["X-Content-Type-Options"] == "nosniff"
    assert health_resp.headers["X-Frame-Options"] == "DENY"
    assert health_resp.headers["Referrer-Policy"] == "no-referrer"


def test_in_memory_rate_limiter_evicts_expired_buckets() -> None:
    now = [10.0]
    limiter = InMemoryRateLimiter(
        max_requests=5,
        window_seconds=60,
        clock=lambda: now[0],
        max_buckets=3,
    )
    limiter.check("ip-1")
    limiter.check("ip-2")
    limiter.check("ip-3")
    assert len(limiter._buckets) == 3

    now[0] = 100.0
    limiter.check("ip-4")
    assert list(limiter._buckets.keys()) == ["ip-4"]


@pytest.mark.asyncio
async def test_untrusted_client_cannot_bypass_rate_limit_with_spoofed_xff(make_client) -> None:
    now = [200.0]

    def _add_ping(app: FastAPI) -> None:
        @app.get("/_test/ping")
        async def _ping():
            return {"ok": True}

    client, _, _ = await make_client(
        rate_limit_enabled=True,
        max_requests=2,
        trusted_proxy_ips=[],
        clock=lambda: now[0],
        extra_routes=_add_ping,
    )

    r1 = await client.get("/_test/ping", headers={"X-Forwarded-For": "198.51.100.1"})
    r2 = await client.get("/_test/ping", headers={"X-Forwarded-For": "198.51.100.2"})
    r3 = await client.get("/_test/ping", headers={"X-Forwarded-For": "198.51.100.3"})
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429


@pytest.mark.asyncio
async def test_login_endpoint_uses_stricter_rate_limit(make_client) -> None:
    now = [300.0]
    client, _, _ = await make_client(
        rate_limit_enabled=True,
        max_requests=60,
        login_max_requests=2,
        clock=lambda: now[0],
    )

    payload = {"email": "nobody@example.com", "password": "wrong-password"}
    a1 = await client.post("/api/v1/admin/auth/login", json=payload)
    a2 = await client.post("/api/v1/admin/auth/login", json=payload)
    a3 = await client.post("/api/v1/admin/auth/login", json=payload)
    assert a1.status_code == 401
    assert a2.status_code == 401
    assert a3.status_code == 429
    assert a3.json()["code"] == "RATE_LIMIT_EXCEEDED"
    assert a3.headers["Retry-After"] == "60"
