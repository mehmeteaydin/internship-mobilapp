from __future__ import annotations

from urllib.parse import urlparse

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.errors import ApiError
from app.modules.admin_auth.models import AdminUser
from app.modules.admin_auth.security import decode_access_token

_bearer_scheme = HTTPBearer(auto_error=False)


def get_request_settings(request: Request) -> Settings:
    """Resolve app-scoped settings if attached to app.state, else global cached settings."""
    return getattr(request.app.state, "settings", None) or get_settings()


def _normalize_origin(raw: str | None) -> str | None:
    if not raw:
        return None
    parsed = urlparse(raw.strip())
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None
    return f"{parsed.scheme.lower()}://{parsed.netloc.lower()}"


def verify_csrf_origin(
    request: Request,
    settings: Settings = Depends(get_request_settings),
) -> None:
    """Enforce Origin/Referer allow-list on cookie-authenticated state-changing endpoints."""
    raw_origin = request.headers.get("Origin") or request.headers.get("Referer")
    origin = _normalize_origin(raw_origin)

    allowed_origins = {
        norm
        for item in settings.cors_origins
        if (norm := _normalize_origin(item)) is not None
    }
    self_origin = _normalize_origin(str(request.base_url))
    if self_origin is not None:
        allowed_origins.add(self_origin)

    if origin is None or origin not in allowed_origins:
        raise ApiError(
            status_code=403,
            code="CSRF_ORIGIN_INVALID",
            message="İstek kaynağı (Origin) güvenlik doğrulamasından geçemedi.",
        )


async def get_current_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_request_settings),
) -> AdminUser:
    """Authenticate and return the active ADMIN user from Bearer JWT."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise ApiError(
            status_code=401,
            code="ADMIN_AUTH_REQUIRED",
            message="Yönetici kimlik doğrulaması gerekli.",
        )

    payload = decode_access_token(credentials.credentials, secret=settings.admin_jwt_secret)
    admin_id = str(payload["sub"])

    stmt = select(AdminUser).where(AdminUser.id == admin_id)
    admin = (await db.execute(stmt)).scalar_one_or_none()
    if admin is None or not admin.is_active:
        raise ApiError(
            status_code=401,
            code="ADMIN_AUTH_INVALID",
            message="Yönetici hesabı aktif değil veya bulunamadı.",
        )

    if admin.role != "ADMIN":
        raise ApiError(
            status_code=403,
            code="ADMIN_ROLE_REQUIRED",
            message="Bu işlem için yönetici yetkisi gerekli.",
        )
    return admin
