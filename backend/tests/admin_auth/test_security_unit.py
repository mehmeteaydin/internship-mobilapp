from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from app.core.errors import ApiError
from app.modules.admin_auth.audit import write_audit_log
from app.modules.admin_auth.bootstrap import ensure_admin_user
from app.modules.admin_auth.models import AuditLog
from app.modules.admin_auth.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_password_hashing_and_verification() -> None:
    h1 = hash_password("StrongAdminPass!2026")
    h2 = hash_password("StrongAdminPass!2026")
    assert h1.startswith("scrypt$")
    assert h1 != h2  # per-user random salt
    assert verify_password("StrongAdminPass!2026", h1) is True
    assert verify_password("WrongPassword", h1) is False
    assert verify_password("StrongAdminPass!2026", "") is False
    assert verify_password("StrongAdminPass!2026", "scrypt$invalid$parts") is False
    assert verify_password("StrongAdminPass!2026", "scrypt$16384$8$1$not-b64$not-b64") is False


def test_access_jwt_create_decode_and_rejection_cases() -> None:
    secret = "unit-test-secret-minimum-32-bytes-long"
    now = datetime.now(timezone.utc)
    token = create_access_token(
        admin_id="admin-1",
        email="komisyon@univ.edu.tr",
        role="ADMIN",
        secret=secret,
        expire_minutes=15,
        now=now,
    )
    claims = decode_access_token(token, secret=secret)
    assert claims["sub"] == "admin-1"
    assert claims["email"] == "komisyon@univ.edu.tr"
    assert claims["role"] == "ADMIN"
    assert claims["type"] == "admin_access"

    # Wrong secret rejected
    with pytest.raises(ApiError) as wrong_secret_exc:
        decode_access_token(token, secret="another-wrong-secret-32-bytes-minimum")
    assert wrong_secret_exc.value.status_code == 401
    assert wrong_secret_exc.value.code == "ADMIN_TOKEN_INVALID"

    # Expired token rejected
    expired_token = create_access_token(
        admin_id="admin-1",
        email="komisyon@univ.edu.tr",
        role="ADMIN",
        secret=secret,
        expire_minutes=5,
        now=now - timedelta(minutes=10),
    )
    with pytest.raises(ApiError) as expired_exc:
        decode_access_token(expired_token, secret=secret)
    assert expired_exc.value.code == "ADMIN_TOKEN_INVALID"

    # Forged alg=none token rejected
    forged_none = jwt.encode(
        {
            "sub": "admin-1",
            "type": "admin_access",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "jti": "jti-1",
        },
        key="",
        algorithm="none",
    )
    with pytest.raises(ApiError):
        decode_access_token(forged_none, secret=secret)

    # Wrong token type rejected
    wrong_type = jwt.encode(
        {
            "sub": "admin-1",
            "type": "student_access",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "jti": "jti-2",
        },
        key=secret,
        algorithm="HS256",
    )
    with pytest.raises(ApiError):
        decode_access_token(wrong_type, secret=secret)


def test_hash_refresh_token_is_deterministic_and_never_plaintext() -> None:
    raw = "opaque-refresh-token-sample"
    digest1 = hash_refresh_token(raw)
    digest2 = hash_refresh_token(raw)
    assert digest1 == digest2
    assert digest1 != raw
    assert len(digest1) == 64


@pytest.mark.asyncio
async def test_write_audit_log_redacts_nested_secrets(auth_db_env) -> None:
    _, session_factory = auth_db_env
    async with session_factory() as session:
        entry = await write_audit_log(
            session,
            admin_id="admin-42",
            action="admin.test_action",
            entity_type="admin_users",
            entity_id="admin-42",
            payload_summary={
                "family_id": "fam-123",
                "password": "PlainPassword!",
                "nested": {
                    "api_key": "sk-secret",
                    "user_password": "Hidden",
                    "safe_label": "Kural Seti",
                },
            },
        )
        await session.commit()

        saved = (await session.execute(select(AuditLog).where(AuditLog.id == entry.id))).scalar_one()
        assert saved.payload_summary["family_id"] == "fam-123"
        assert saved.payload_summary["password"] == "[REDACTED]"
        assert saved.payload_summary["nested"]["api_key"] == "[REDACTED]"
        assert saved.payload_summary["nested"]["user_password"] == "[REDACTED]"
        assert saved.payload_summary["nested"]["safe_label"] == "Kural Seti"


@pytest.mark.asyncio
async def test_ensure_admin_user_is_idempotent(auth_db_env) -> None:
    _, session_factory = auth_db_env
    async with session_factory() as session:
        user1, created1 = await ensure_admin_user(
            session,
            email="  Komisyon.Admin@Univ.Edu.Tr ",
            password="InitialPassword123!",
            full_name="Bölüm Staj Komisyonu",
        )
        user2, created2 = await ensure_admin_user(
            session,
            email="komisyon.admin@univ.edu.tr",
            password="DifferentPassword456!",
            full_name="Başka İsim",
        )
        assert created1 is True
        assert created2 is False
        assert user1.id == user2.id
        assert user2.email == "komisyon.admin@univ.edu.tr"
        assert verify_password("InitialPassword123!", user2.password_hash) is True
