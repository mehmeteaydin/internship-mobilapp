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


@pytest.mark.asyncio
async def test_t07_login_timing_parity_registered_vs_unregistered_email(auth_db_env) -> None:
    import statistics
    import time

    from app.core.config import Settings
    from app.core.errors import ApiError
    from app.modules.admin_auth.service import AdminAuthService, LoginBackoffTracker

    _, session_factory = auth_db_env
    settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        admin_jwt_secret="timing-test-jwt-secret-min-32-bytes!",
    )
    high_threshold_backoff = LoginBackoffTracker(free_attempts=100)

    async with session_factory() as session:
        await ensure_admin_user(
            session,
            email="registered.timing@erciyes.edu.tr",
            password="CorrectPassword123!",
            full_name="Timing Admin",
        )

    reg_times: list[float] = []
    unreg_times: list[float] = []
    for idx in range(7):
        async with session_factory() as session:
            svc = AdminAuthService(session, settings, login_backoff=high_threshold_backoff)
            t0 = time.perf_counter()
            with pytest.raises(ApiError) as exc_reg:
                await svc.authenticate_and_issue_tokens(
                    "registered.timing@erciyes.edu.tr",
                    f"WrongPass-{idx}",
                )
            reg_times.append(time.perf_counter() - t0)
            assert exc_reg.value.status_code == 401

        async with session_factory() as session:
            svc = AdminAuthService(session, settings, login_backoff=high_threshold_backoff)
            t0 = time.perf_counter()
            with pytest.raises(ApiError) as exc_unreg:
                await svc.authenticate_and_issue_tokens(
                    f"nonexistent-{idx}@erciyes.edu.tr",
                    f"WrongPass-{idx}",
                )
            unreg_times.append(time.perf_counter() - t0)
            assert exc_unreg.value.status_code == 401

    med_reg = statistics.median(reg_times)
    med_unreg = statistics.median(unreg_times)
    diff_ratio = abs(med_reg - med_unreg) / max(med_reg, med_unreg)
    assert diff_ratio < 0.20, (
        f"Timing difference too large: registered={med_reg*1000:.2f}ms "
        f"vs unregistered={med_unreg*1000:.2f}ms (diff={diff_ratio*100:.1f}%)"
    )


@pytest.mark.asyncio
async def test_t07_email_exponential_backoff_and_recovery(auth_db_env) -> None:
    from app.core.config import Settings
    from app.core.errors import ApiError
    from app.modules.admin_auth.service import AdminAuthService, LoginBackoffTracker

    _, session_factory = auth_db_env
    settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        admin_jwt_secret="backoff-test-jwt-secret-min-32-bytes!",
    )
    now = [100.0]
    tracker = LoginBackoffTracker(clock=lambda: now[0])

    async with session_factory() as session:
        await ensure_admin_user(
            session,
            email="backoff.admin@erciyes.edu.tr",
            password="RightPassword123!",
            full_name="Backoff Admin",
        )

    async with session_factory() as session:
        svc = AdminAuthService(session, settings, login_backoff=tracker)
        # First 3 failures are allowed (401)
        for _ in range(3):
            with pytest.raises(ApiError) as exc:
                await svc.authenticate_and_issue_tokens("backoff.admin@erciyes.edu.tr", "wrong")
            assert exc.value.status_code == 401

        # 4th attempt immediately hits 2s backoff (429 + Retry-After)
        with pytest.raises(ApiError) as exc_b1:
            await svc.authenticate_and_issue_tokens("backoff.admin@erciyes.edu.tr", "wrong")
        assert exc_b1.value.status_code == 429
        assert exc_b1.value.code == "LOGIN_BACKOFF_ACTIVE"
        assert exc_b1.value.headers["Retry-After"] == "2"

        # After 2s -> allowed again; failing triggers 4s backoff
        now[0] += 2.1
        with pytest.raises(ApiError) as exc_f4:
            await svc.authenticate_and_issue_tokens("backoff.admin@erciyes.edu.tr", "wrong")
        assert exc_f4.value.status_code == 401
        with pytest.raises(ApiError) as exc_b2:
            await svc.authenticate_and_issue_tokens("backoff.admin@erciyes.edu.tr", "wrong")
        assert exc_b2.value.status_code == 429
        assert exc_b2.value.headers["Retry-After"] == "4"

        # After 4s -> failing triggers 8s backoff
        now[0] += 4.1
        with pytest.raises(ApiError) as exc_f5:
            await svc.authenticate_and_issue_tokens("backoff.admin@erciyes.edu.tr", "wrong")
        assert exc_f5.value.status_code == 401
        with pytest.raises(ApiError) as exc_b3:
            await svc.authenticate_and_issue_tokens("backoff.admin@erciyes.edu.tr", "wrong")
        assert exc_b3.value.status_code == 429
        assert exc_b3.value.headers["Retry-After"] == "8"

        # Wait out backoff -> valid login succeeds and resets counter (not permanently locked!)
        now[0] += 8.1
        admin, access_token, _ = await svc.authenticate_and_issue_tokens(
            "backoff.admin@erciyes.edu.tr",
            "RightPassword123!",
        )
        assert admin.email == "backoff.admin@erciyes.edu.tr"
        assert access_token
        assert tracker.retry_after("backoff.admin@erciyes.edu.tr") == 0


@pytest.mark.asyncio
async def test_t07_rotate_refresh_token_uses_for_update_clause(auth_db_env) -> None:
    from sqlalchemy.dialects import postgresql

    from app.core.config import Settings
    from app.modules.admin_auth.service import AdminAuthService

    _, session_factory = auth_db_env
    settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        admin_jwt_secret="forupdate-test-jwt-secret-min-32-bytes!",
    )
    async with session_factory() as session:
        await ensure_admin_user(
            session,
            email="lock.admin@erciyes.edu.tr",
            password="StrongPassword123!",
            full_name="Lock Admin",
        )
        svc = AdminAuthService(session, settings)
        _, _, raw_refresh = await svc.authenticate_and_issue_tokens(
            "lock.admin@erciyes.edu.tr",
            "StrongPassword123!",
        )

    captured_sql: list[str] = []
    async with session_factory() as session:
        orig_execute = session.execute

        async def _spy_execute(stmt, *args, **kwargs):
            compiled = str(stmt.compile(dialect=postgresql.dialect()))
            captured_sql.append(compiled)
            return await orig_execute(stmt, *args, **kwargs)

        session.execute = _spy_execute  # type: ignore[method-assign]
        svc = AdminAuthService(session, settings)
        await svc.rotate_refresh_token(raw_refresh)

    assert any("admin_refresh_sessions" in q and "FOR UPDATE" in q for q in captured_sql), (
        f"Expected SELECT ... FOR UPDATE on admin_refresh_sessions, got: {captured_sql}"
    )


@pytest.mark.asyncio
async def test_t07_pg_parallel_refresh_rotation_allows_only_one() -> None:
    import asyncio
    import os

    pg_url = os.getenv("TEST_POSTGRES_URL")
    if not pg_url:
        pytest.skip("TEST_POSTGRES_URL not set; skipping real PostgreSQL parallel refresh test")

    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from app.core.config import Settings
    from app.core.db_models import Base, RagBase
    from app.core.errors import ApiError
    from app.modules.admin_auth.service import AdminAuthService

    engine = create_async_engine(pg_url, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(RagBase.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    settings = Settings(
        _env_file=None,
        database_url=pg_url,
        admin_jwt_secret="pg-parallel-jwt-secret-min-32-bytes!",
    )
    try:
        async with session_factory() as session:
            await ensure_admin_user(
                session,
                email="pg.parallel@erciyes.edu.tr",
                password="StrongPassword123!",
                full_name="PG Parallel Admin",
            )
            svc = AdminAuthService(session, settings)
            _, _, raw_refresh = await svc.authenticate_and_issue_tokens(
                "pg.parallel@erciyes.edu.tr",
                "StrongPassword123!",
            )

        async def _attempt() -> int:
            async with session_factory() as s:
                try:
                    await AdminAuthService(s, settings).rotate_refresh_token(raw_refresh)
                    return 200
                except ApiError as exc:
                    return exc.status_code

        statuses = await asyncio.gather(*[_attempt() for _ in range(5)])
        assert statuses.count(200) == 1
        assert statuses.count(401) == 4
    finally:
        await engine.dispose()
