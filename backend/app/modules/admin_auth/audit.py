from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.admin_auth.models import AuditLog

_SENSITIVE_KEYS = {
    "password",
    "password_hash",
    "token",
    "access_token",
    "refresh_token",
    "secret",
    "api_key",
}


def _is_sensitive_key(key: str) -> bool:
    lowered = key.strip().lower()
    return (
        lowered in _SENSITIVE_KEYS
        or lowered.endswith("_password")
        or lowered.endswith("_secret")
        or lowered.endswith("_token")
    )


def _redact_summary(value: Any) -> Any:
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for key, item in value.items():
            if _is_sensitive_key(str(key)):
                cleaned[str(key)] = "[REDACTED]"
            else:
                cleaned[str(key)] = _redact_summary(item)
        return cleaned
    if isinstance(value, list):
        return [_redact_summary(item) for item in value]
    return value


async def write_audit_log(
    db: AsyncSession,
    *,
    admin_id: str,
    action: str,
    entity_type: str,
    entity_id: str,
    payload_summary: dict[str, Any] | None = None,
) -> AuditLog:
    """Persist an immutable audit log entry inside the active DB transaction."""
    sanitized_summary = _redact_summary(payload_summary) if payload_summary is not None else None
    entry = AuditLog(
        admin_id=admin_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        payload_summary=sanitized_summary,
    )
    db.add(entry)
    await db.flush()
    return entry
