from __future__ import annotations

import json
import logging
import re
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

_SAFE_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
_BEARER_RE = re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)?")
_SK_KEY_RE = re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b")
_API_KEY_KV_RE = re.compile(r"(?i)(api[_-]?key\s*[:=]\s*)([^\s,;'\"}]+)")
_PASSWORD_KV_RE = re.compile(r"(?i)(password\s*[:=]\s*)([^\s,;'\"}]+)")
_JSON_SECRET_RE = re.compile(
    r'(?i)"(password|parola|secret|token|refresh_token|access_token|api_key)"\s*:\s*"[^"]*"'
)
_TCKN_RE = re.compile(r"\b\d{11}\b")


def sanitize_log_text(text: str) -> str:
    """Mask secrets, tokens, passwords, and 11-digit national IDs from log output."""
    if not text:
        return text
    cleaned = _BEARER_RE.sub("Bearer [REDACTED]", text)
    cleaned = _JWT_RE.sub("[REDACTED]", cleaned)
    cleaned = _SK_KEY_RE.sub("[REDACTED]", cleaned)
    cleaned = _API_KEY_KV_RE.sub(r"\1[REDACTED]", cleaned)
    cleaned = _PASSWORD_KV_RE.sub(r"\1[REDACTED]", cleaned)
    cleaned = _JSON_SECRET_RE.sub(r'"\1": "[REDACTED]"', cleaned)
    cleaned = _TCKN_RE.sub("[REDACTED]", cleaned)
    return cleaned


class SanitizingJsonFormatter(logging.Formatter):
    """Structured JSON formatter that strips secrets and PII before emitting logs."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, str] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": request_id_ctx.get(),
            "message": sanitize_log_text(record.getMessage()),
        }
        if record.exc_info:
            payload["exception"] = sanitize_log_text(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(level: str = "INFO") -> None:
    """Configure root handler with sanitizing JSON formatting."""
    root = logging.getLogger()
    root.setLevel(level.upper())

    formatter = SanitizingJsonFormatter()
    if not root.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(formatter)
        root.addHandler(handler)
    else:
        for existing in root.handlers:
            if type(existing).__name__ in {"LogCaptureHandler", "_LiveLoggingNullHandler"}:
                continue
            existing.setFormatter(formatter)


def _resolve_request_id(raw: str | None) -> str:
    if raw and _SAFE_REQUEST_ID_RE.match(raw.strip()):
        return raw.strip()
    return uuid.uuid4().hex


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Assign and propagate X-Request-ID across request state, logs, and responses."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        req_id = _resolve_request_id(request.headers.get("X-Request-ID"))
        request.state.request_id = req_id
        token = request_id_ctx.set(req_id)
        try:
            response = await call_next(request)
            response.headers["X-Request-ID"] = req_id
            response.headers.setdefault("X-Content-Type-Options", "nosniff")
            response.headers.setdefault("X-Frame-Options", "DENY")
            response.headers.setdefault("Referrer-Policy", "no-referrer")
            return response
        finally:
            request_id_ctx.reset(token)
