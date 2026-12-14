from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import utcnow
from app.core.errors import ApiError
from app.modules.admin_auth.audit import write_audit_log
from app.modules.admin_auth.models import AdminRefreshSession, AdminUser
from app.modules.admin_auth.security import (
    create_access_token,
    generate_refresh_token,
    hash_refresh_token,
    verify_password,
)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class AdminAuthService:
    """Service layer handling admin login, refresh rotation with family reuse detection, and logout."""

    def __init__(self, db: AsyncSession, settings: Settings) -> None:
        self.db = db
        self.settings = settings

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

        stmt = select(AdminUser).where(AdminUser.email == normalized_email)
        admin = (await self.db.execute(stmt)).scalar_one_or_none()
        if admin is None or not verify_password(password, admin.password_hash):
            raise ApiError(
                status_code=401,
                code="INVALID_CREDENTIALS",
                message="Geçersiz e-posta veya parola.",
            )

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
        stmt = select(AdminRefreshSession).where(AdminRefreshSession.token_hash == token_hash)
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
        stmt = select(AdminRefreshSession).where(AdminRefreshSession.token_hash == token_hash)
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
