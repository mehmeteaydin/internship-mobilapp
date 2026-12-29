from __future__ import annotations

import math
import threading
import time
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import utcnow
from app.core.errors import ApiError
from app.modules.admin_auth.audit import write_audit_log
from app.modules.admin_auth.models import AdminRefreshSession, AdminUser
from app.modules.admin_auth.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    verify_password,
)


class LoginBackoffTracker:
    """Per-email exponential backoff tracker (no permanent lockout)."""

    def __init__(
        self,
        *,
        clock: Callable[[], float] | None = None,
        free_attempts: int = 3,
        base_delay_seconds: float = 2.0,
        max_delay_seconds: float = 60.0,
        max_entries: int = 10_000,
    ) -> None:
        self._clock = clock or time.monotonic
        self.free_attempts = free_attempts
        self.base_delay_seconds = base_delay_seconds
        self.max_delay_seconds = max_delay_seconds
        self.max_entries = max_entries
        self._lock = threading.Lock()
        # email -> (failure_count, blocked_until_monotonic, last_seen_monotonic)
        self._state: dict[str, tuple[int, float, float]] = {}

    def _evict_stale_locked(self, now: float) -> None:
        stale_cutoff = now - max(self.max_delay_seconds * 2, 300.0)
        stale_keys = [
            key
            for key, (_, blocked_until, last_seen) in self._state.items()
            if blocked_until <= now and last_seen <= stale_cutoff
        ]
        for key in stale_keys:
            del self._state[key]

    def retry_after(self, email: str) -> int:
        now = self._clock()
        with self._lock:
            entry = self._state.get(email)
            if entry is None:
                return 0
            _, blocked_until, _ = entry
            if blocked_until <= now:
                return 0
            return max(1, math.ceil(blocked_until - now))

    def record_failure(self, email: str) -> int:
        now = self._clock()
        with self._lock:
            if len(self._state) >= self.max_entries:
                self._evict_stale_locked(now)
            prev = self._state.get(email)
            failures = (prev[0] if prev is not None else 0) + 1
            if failures < self.free_attempts:
                self._state[email] = (failures, 0.0, now)
                return 0
            exponent = failures - self.free_attempts
            delay = min(self.max_delay_seconds, self.base_delay_seconds * (2**exponent))
            self._state[email] = (failures, now + delay, now)
            return max(1, math.ceil(delay))

    def reset(self, email: str) -> None:
        with self._lock:
            self._state.pop(email, None)


_DEFAULT_LOGIN_BACKOFF = LoginBackoffTracker()


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class AdminAuthService:
    """Service layer handling admin login, refresh rotation with family reuse detection, and logout."""

    def __init__(
        self,
        db: AsyncSession,
        settings: Settings,
        *,
        login_backoff: LoginBackoffTracker | None = None,
    ) -> None:
        self.db = db
        self.settings = settings
        self.login_backoff = login_backoff if login_backoff is not None else _DEFAULT_LOGIN_BACKOFF

    async def _revoke_family(self, family_id: str, *, revoked_at: datetime) -> None:
        stmt = (
            update(AdminRefreshSession)
            .where(
                AdminRefreshSession.family_id == family_id,
                AdminRefreshSession.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )
        await self.db.execute(stmt)

    async def authenticate_and_issue_tokens(
        self,
        email: str,
        password: str,
        *,
        now: datetime | None = None,
    ) -> tuple[AdminUser, str, str]:
        current = now or utcnow()
        normalized_email = email.strip().lower()

        wait_seconds = self.login_backoff.retry_after(normalized_email)
        if wait_seconds > 0:
            raise ApiError(
                status_code=429,
                code="LOGIN_BACKOFF_ACTIVE",
                message="Çok fazla başarısız giriş denemesi yapıldı. Lütfen kısa süre sonra tekrar deneyin.",
                details={"retry_after_seconds": wait_seconds},
                headers={"Retry-After": str(wait_seconds)},
            )

        stmt = select(AdminUser).where(AdminUser.email == normalized_email)
        admin = (await self.db.execute(stmt)).scalar_one_or_none()
        # Always run scrypt verification to prevent email-enumeration timing leaks.
        candidate_hash = admin.password_hash if admin is not None else DUMMY_PASSWORD_HASH
        password_ok = verify_password(password, candidate_hash)
        if admin is None or not password_ok:
            self.login_backoff.record_failure(normalized_email)
            raise ApiError(
                status_code=401,
                code="INVALID_CREDENTIALS",
                message="Geçersiz e-posta veya parola.",
            )

        self.login_backoff.reset(normalized_email)

        if not admin.is_active:
            raise ApiError(
                status_code=403,
                code="ADMIN_INACTIVE",
                message="Yönetici hesabı devre dışı bırakılmış.",
            )

        family_id = str(uuid.uuid4())
        raw_refresh = generate_refresh_token()
        refresh_session = AdminRefreshSession(
            admin_user_id=admin.id,
            token_hash=hash_refresh_token(raw_refresh),
            family_id=family_id,
            issued_at=current,
            expires_at=current + timedelta(days=self.settings.admin_refresh_token_expire_days),
        )
        self.db.add(refresh_session)
        await self.db.flush()

        access_token = create_access_token(
            admin_id=admin.id,
            email=admin.email,
            role=admin.role,
            secret=self.settings.admin_jwt_secret,
            expire_minutes=self.settings.admin_access_token_expire_minutes,
            now=current,
        )

        await write_audit_log(
            self.db,
            admin_id=admin.id,
            action="admin.login",
            entity_type="admin_users",
            entity_id=admin.id,
            payload_summary={"family_id": family_id},
        )
        await self.db.commit()
        return admin, access_token, raw_refresh

    async def rotate_refresh_token(
        self,
        raw_refresh_token: str | None,
        *,
        now: datetime | None = None,
    ) -> tuple[AdminUser, str, str]:
        current = now or utcnow()
        if not raw_refresh_token:
            raise ApiError(
                status_code=401,
                code="REFRESH_TOKEN_INVALID",
                message="Yenileme oturumu geçersiz.",
            )

        token_hash = hash_refresh_token(raw_refresh_token)
        stmt = (
            select(AdminRefreshSession)
            .where(AdminRefreshSession.token_hash == token_hash)
            .with_for_update()
        )
        session = (await self.db.execute(stmt)).scalar_one_or_none()
        if session is None:
            raise ApiError(
                status_code=401,
                code="REFRESH_TOKEN_INVALID",
                message="Yenileme oturumu geçersiz.",
            )

        # Reuse detection: if a rotated or revoked token is presented again, revoke the whole family.
        if session.revoked_at is not None or session.replaced_by_id is not None:
            await self._revoke_family(session.family_id, revoked_at=current)
            await write_audit_log(
                self.db,
                admin_id=session.admin_user_id,
                action="admin.refresh_reuse_detected",
                entity_type="admin_refresh_sessions",
                entity_id=session.family_id,
                payload_summary={"reused_session_id": session.id},
            )
            await self.db.commit()
            raise ApiError(
                status_code=401,
                code="REFRESH_TOKEN_REUSED",
                message="Oturum güvenliği ihlali tespit edildi; tüm ilişkili oturumlar sonlandırıldı.",
            )

        if _as_utc(session.expires_at) <= current:
            session.revoked_at = current
            await self.db.commit()
            raise ApiError(
                status_code=401,
                code="REFRESH_TOKEN_EXPIRED",
                message="Oturum süresi doldu; lütfen yeniden giriş yapın.",
            )

        admin_stmt = select(AdminUser).where(AdminUser.id == session.admin_user_id)
        admin = (await self.db.execute(admin_stmt)).scalar_one_or_none()
        if admin is None or not admin.is_active:
            await self._revoke_family(session.family_id, revoked_at=current)
            await self.db.commit()
            raise ApiError(
                status_code=401,
                code="ADMIN_INACTIVE",
                message="Yönetici hesabı aktif değil.",
            )

        new_raw_refresh = generate_refresh_token()
        new_session = AdminRefreshSession(
            admin_user_id=admin.id,
            token_hash=hash_refresh_token(new_raw_refresh),
            family_id=session.family_id,
            issued_at=current,
            expires_at=current + timedelta(days=self.settings.admin_refresh_token_expire_days),
        )
        self.db.add(new_session)
        await self.db.flush()

        session.revoked_at = current
        session.replaced_by_id = new_session.id

        access_token = create_access_token(
            admin_id=admin.id,
            email=admin.email,
            role=admin.role,
            secret=self.settings.admin_jwt_secret,
            expire_minutes=self.settings.admin_access_token_expire_minutes,
            now=current,
        )
        await self.db.commit()
        return admin, access_token, new_raw_refresh

    async def logout_session(
        self,
        raw_refresh_token: str | None,
        *,
        now: datetime | None = None,
    ) -> None:
        if not raw_refresh_token:
            return
        current = now or utcnow()
        token_hash = hash_refresh_token(raw_refresh_token)
        stmt = (
            select(AdminRefreshSession)
            .where(AdminRefreshSession.token_hash == token_hash)
            .with_for_update()
        )
        session = (await self.db.execute(stmt)).scalar_one_or_none()
        if session is None:
            return

        await self._revoke_family(session.family_id, revoked_at=current)
        await write_audit_log(
            self.db,
            admin_id=session.admin_user_id,
            action="admin.logout",
            entity_type="admin_refresh_sessions",
            entity_id=session.family_id,
            payload_summary={"session_id": session.id},
        )
        await self.db.commit()
