from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.modules.admin_auth.bootstrap import ensure_admin_user
from app.modules.admin_auth.models import AdminRefreshSession, AdminUser, AuditLog
from app.modules.admin_auth.security import hash_password, hash_refresh_token
from app.modules.rules_engine.evaluator import istanbul_today

VALID_ORIGIN = "http://localhost:5173"


async def _seed_admin(
    session_factory,
    *,
    email: str = "komisyon@univ.edu.tr",
    password: str = "Komisyon2026!",
    full_name: str = "Staj Komisyonu",
    is_active: bool = True,
    role: str = "ADMIN",
) -> AdminUser:
    async with session_factory() as session:
        if is_active and role == "ADMIN":
            user, _ = await ensure_admin_user(
                session,
                email=email,
                password=password,
                full_name=full_name,
            )
            return user
        user = AdminUser(
            email=email.strip().lower(),
            full_name=full_name,
            password_hash=hash_password(password),
            role=role,
            is_active=is_active,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


@pytest.mark.asyncio
async def test_login_success_sets_httponly_cookie_hashes_token_and_writes_audit_log(
    make_auth_app,
) -> None:
    build_app, new_client = make_auth_app
    app, settings, session_factory = build_app()
    admin = await _seed_admin(session_factory)
    ac = new_client(app)

    resp = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "KOMISYON@univ.edu.tr", "password": "Komisyon2026!"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["admin"] == {
        "id": admin.id,
        "email": "komisyon@univ.edu.tr",
        "role": "ADMIN",
        "full_name": "Staj Komisyonu",
    }

    set_cookie = resp.headers.get("set-cookie", "")
    assert f"{settings.admin_refresh_cookie_name}=" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "SameSite=lax" in set_cookie
    assert f"Path={settings.admin_refresh_cookie_path}" in set_cookie

    raw_cookie = resp.cookies.get(settings.admin_refresh_cookie_name)
    assert raw_cookie

    async with session_factory() as session:
        sessions = (await session.execute(select(AdminRefreshSession))).scalars().all()
        assert len(sessions) == 1
        assert sessions[0].token_hash == hash_refresh_token(raw_cookie)
        assert sessions[0].token_hash != raw_cookie
        assert sessions[0].revoked_at is None

        logs = (
            await session.execute(select(AuditLog).where(AuditLog.action == "admin.login"))
        ).scalars().all()
        assert len(logs) == 1
        assert logs[0].admin_id == admin.id


@pytest.mark.asyncio
async def test_login_rejects_invalid_credentials_and_inactive_admin(make_auth_app) -> None:
    build_app, new_client = make_auth_app
    app, _, session_factory = build_app()
    await _seed_admin(session_factory, email="active@univ.edu.tr", password="ValidPass123!")
    await _seed_admin(
        session_factory,
        email="disabled@univ.edu.tr",
        password="DisabledPass123!",
        is_active=False,
    )
    ac = new_client(app)

    bad_pass = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "active@univ.edu.tr", "password": "WrongPassword!"},
    )
    assert bad_pass.status_code == 401
    assert bad_pass.json()["code"] == "INVALID_CREDENTIALS"

    unknown = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "missing@univ.edu.tr", "password": "ValidPass123!"},
    )
    assert unknown.status_code == 401
    assert unknown.json()["code"] == "INVALID_CREDENTIALS"

    inactive = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "disabled@univ.edu.tr", "password": "DisabledPass123!"},
    )
    assert inactive.status_code == 403
    assert inactive.json()["code"] == "ADMIN_INACTIVE"


@pytest.mark.asyncio
async def test_me_requires_valid_bearer_token_and_rejects_inactive_or_forged_tokens(
    make_auth_app,
) -> None:
    build_app, new_client = make_auth_app
    app, _, session_factory = build_app()
    admin = await _seed_admin(session_factory)
    ac = new_client(app)

    unauth = await ac.get("/api/v1/admin/auth/me")
    assert unauth.status_code == 401
    assert unauth.json()["code"] == "ADMIN_AUTH_REQUIRED"

    forged = await ac.get(
        "/api/v1/admin/auth/me",
        headers={"Authorization": "Bearer not.a.real.jwt"},
    )
    assert forged.status_code == 401
    assert forged.json()["code"] == "ADMIN_TOKEN_INVALID"

    login_resp = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    access_token = login_resp.json()["access_token"]

    me_resp = await ac.get(
        "/api/v1/admin/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == admin.email

    # Deactivating admin invalidates subsequent access token usage
    async with session_factory() as session:
        db_admin = await session.get(AdminUser, admin.id)
        assert db_admin is not None
        db_admin.is_active = False
        await session.commit()

    me_after_disable = await ac.get(
        "/api/v1/admin/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_after_disable.status_code == 401
    assert me_after_disable.json()["code"] == "ADMIN_AUTH_INVALID"


@pytest.mark.asyncio
async def test_refresh_rotates_token_and_preserves_family_id(make_auth_app) -> None:
    build_app, new_client = make_auth_app
    app, settings, session_factory = build_app()
    await _seed_admin(session_factory)
    ac = new_client(app)

    login_resp = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    r1 = login_resp.cookies.get(settings.admin_refresh_cookie_name)
    assert r1

    refresh_resp = await ac.post(
        "/api/v1/admin/auth/refresh",
        headers={"Origin": VALID_ORIGIN},
    )
    assert refresh_resp.status_code == 200
    body = refresh_resp.json()
    assert body["access_token"]
    assert body["admin"]["email"] == "komisyon@univ.edu.tr"

    r2 = refresh_resp.cookies.get(settings.admin_refresh_cookie_name)
    assert r2 and r2 != r1

    async with session_factory() as session:
        rows = (
            await session.execute(select(AdminRefreshSession).order_by(AdminRefreshSession.issued_at.asc()))
        ).scalars().all()
        assert len(rows) == 2
        s1, s2 = rows[0], rows[1]
        assert s1.family_id == s2.family_id
        assert s1.revoked_at is not None
        assert s1.replaced_by_id == s2.id
        assert s2.revoked_at is None


@pytest.mark.asyncio
async def test_reusing_rotated_refresh_token_revokes_entire_family_and_logs_audit(
    make_auth_app,
) -> None:
    build_app, new_client = make_auth_app
    app, settings, session_factory = build_app()
    admin = await _seed_admin(session_factory)
    cookie_name = settings.admin_refresh_cookie_name

    legit_client = new_client(app)
    attacker = new_client(app)

    login_resp = await legit_client.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    r1 = login_resp.cookies.get(cookie_name)
    assert r1

    # Legitimate client rotates R1 -> R2
    rotate_resp = await legit_client.post(
        "/api/v1/admin/auth/refresh",
        headers={"Origin": VALID_ORIGIN},
    )
    assert rotate_resp.status_code == 200
    r2 = rotate_resp.cookies.get(cookie_name)
    assert r2 and r2 != r1

    # Attacker replays stolen R1 using an isolated client
    replay_resp = await attacker.post(
        "/api/v1/admin/auth/refresh",
        headers={"Origin": VALID_ORIGIN, "Cookie": f"{cookie_name}={r1}"},
    )
    assert replay_resp.status_code == 401
    assert replay_resp.json()["code"] == "REFRESH_TOKEN_REUSED"
    assert "Max-Age=0" in replay_resp.headers.get("set-cookie", "")

    # Now legitimate R2 must ALSO be rejected because the whole family was revoked
    legit_after_breach = await legit_client.post(
        "/api/v1/admin/auth/refresh",
        headers={"Origin": VALID_ORIGIN},
    )
    assert legit_after_breach.status_code == 401
    assert legit_after_breach.json()["code"] == "REFRESH_TOKEN_REUSED"

    async with session_factory() as session:
        all_sessions = (await session.execute(select(AdminRefreshSession))).scalars().all()
        assert len(all_sessions) == 2
        assert all(s.revoked_at is not None for s in all_sessions)

        reuse_logs = (
            await session.execute(
                select(AuditLog).where(AuditLog.action == "admin.refresh_reuse_detected")
            )
        ).scalars().all()
        assert len(reuse_logs) >= 1
        assert reuse_logs[0].admin_id == admin.id


@pytest.mark.asyncio
async def test_expired_refresh_token_returns_401_and_clears_cookie(make_auth_app) -> None:
    build_app, new_client = make_auth_app
    app, settings, session_factory = build_app()
    await _seed_admin(session_factory)
    cookie_name = settings.admin_refresh_cookie_name
    ac = new_client(app)

    login_resp = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    raw_r1 = login_resp.cookies.get(cookie_name)
    assert raw_r1

    async with session_factory() as session:
        sess = (
            await session.execute(
                select(AdminRefreshSession).where(
                    AdminRefreshSession.token_hash == hash_refresh_token(raw_r1)
                )
            )
        ).scalar_one()
        sess.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        await session.commit()

    resp = await ac.post(
        "/api/v1/admin/auth/refresh",
        headers={"Origin": VALID_ORIGIN},
    )
    assert resp.status_code == 401
    assert resp.json()["code"] == "REFRESH_TOKEN_EXPIRED"
    assert "Max-Age=0" in resp.headers.get("set-cookie", "")


@pytest.mark.asyncio
async def test_csrf_origin_validation_blocks_missing_or_evil_origin_and_allows_valid_origin_or_referer(
    make_auth_app,
) -> None:
    build_app, new_client = make_auth_app
    app, settings, session_factory = build_app()
    await _seed_admin(session_factory)
    ac = new_client(app)

    login_resp = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    assert login_resp.status_code == 200

    # Missing Origin & Referer -> 403
    no_origin = await ac.post("/api/v1/admin/auth/refresh")
    assert no_origin.status_code == 403
    assert no_origin.json()["code"] == "CSRF_ORIGIN_INVALID"

    # Untrusted Origin -> 403
    evil_origin = await ac.post(
        "/api/v1/admin/auth/logout",
        headers={"Origin": "https://evil.example.com"},
    )
    assert evil_origin.status_code == 403
    assert evil_origin.json()["code"] == "CSRF_ORIGIN_INVALID"

    # Trusted Referer fallback -> allowed
    referer_refresh = await ac.post(
        "/api/v1/admin/auth/refresh",
        headers={"Referer": "http://localhost:5173/admin/rules"},
    )
    assert referer_refresh.status_code == 200
    assert referer_refresh.cookies.get(settings.admin_refresh_cookie_name)


@pytest.mark.asyncio
async def test_logout_revokes_family_clears_cookie_and_logs_audit(make_auth_app) -> None:
    build_app, new_client = make_auth_app
    app, settings, session_factory = build_app()
    admin = await _seed_admin(session_factory)
    cookie_name = settings.admin_refresh_cookie_name
    ac = new_client(app)

    login_resp = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    r1 = login_resp.cookies.get(cookie_name)
    assert r1

    logout_resp = await ac.post(
        "/api/v1/admin/auth/logout",
        headers={"Origin": VALID_ORIGIN},
    )
    assert logout_resp.status_code == 204
    assert "Max-Age=0" in logout_resp.headers.get("set-cookie", "")

    # Presenting R1 afterwards fails
    retry = await ac.post(
        "/api/v1/admin/auth/refresh",
        headers={"Origin": VALID_ORIGIN, "Cookie": f"{cookie_name}={r1}"},
    )
    assert retry.status_code == 401

    async with session_factory() as session:
        logs = (
            await session.execute(select(AuditLog).where(AuditLog.action == "admin.logout"))
        ).scalars().all()
        assert len(logs) == 1
        assert logs[0].admin_id == admin.id


@pytest.mark.asyncio
async def test_rag_admin_endpoints_enforce_real_get_current_admin_and_record_audit_log(
    make_auth_app,
) -> None:
    build_app, new_client = make_auth_app
    app, _, session_factory = build_app()
    admin = await _seed_admin(session_factory)
    ac = new_client(app)

    # No auth -> 401 from real get_current_admin
    unauth = await ac.get("/api/v1/admin/rag/sources")
    assert unauth.status_code == 401
    assert unauth.json()["code"] == "ADMIN_AUTH_REQUIRED"

    # Login with real credentials
    login_resp = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    access_token = login_resp.json()["access_token"]

    # Create RAG source with real Bearer JWT
    create_resp = await ac.post(
        "/api/v1/admin/rag/sources",
        headers={"Authorization": f"Bearer {access_token}"},
        json={
            "source_title": "Entegrasyon Yönergesi",
            "source_url": "https://ym.erciyes.edu.tr/staj-yonergesi",
            "source_type": "DIRECTIVE",
            "priority": 1,
            "published_at": "2026-11-27T10:00:00Z",
            "source_version": "2026.1",
            "raw_content": "## Madde 1 — Amaç\nStaj esaslarını düzenler.",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["uploaded_by"] == admin.email

    async with session_factory() as session:
        rag_logs = (
            await session.execute(select(AuditLog).where(AuditLog.action == "rag.source_created"))
        ).scalars().all()
        assert len(rag_logs) == 1
        assert rag_logs[0].admin_id == admin.email
        assert rag_logs[0].entity_id == created["id"]


@pytest.mark.asyncio
async def test_t09_audit_logs_endpoint_requires_admin_and_supports_filters_and_pagination(
    make_auth_app,
) -> None:
    from datetime import date, timedelta

    build_app, new_client = make_auth_app
    app, _, session_factory = build_app()
    await _seed_admin(session_factory)
    ac = new_client(app)

    # No token -> 401
    unauth = await ac.get("/api/v1/admin/audit-logs")
    assert unauth.status_code == 401

    # Login twice so we have >=2 admin.login entries
    login1 = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    assert login1.status_code == 200
    token = login1.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    login2 = await ac.post(
        "/api/v1/admin/auth/login",
        json={"email": "komisyon@univ.edu.tr", "password": "Komisyon2026!"},
    )
    assert login2.status_code == 200

    # Filter by action + pagination
    page = await ac.get(
        "/api/v1/admin/audit-logs?action=admin.login&limit=1&offset=0",
        headers=headers,
    )
    assert page.status_code == 200
    assert int(page.headers["X-Total-Count"]) >= 2
    items = page.json()
    assert len(items) == 1
    assert items[0]["action"] == "admin.login"
    assert "created_at" in items[0]

    # Date filter: future from_date returns empty
    tomorrow = (date.today() + timedelta(days=2)).isoformat()
    empty = await ac.get(
        f"/api/v1/admin/audit-logs?from_date={tomorrow}",
        headers=headers,
    )
    assert empty.status_code == 200
    assert empty.json() == []
    assert empty.headers["X-Total-Count"] == "0"

    # Date filter: including today returns records
    today_iso = istanbul_today().isoformat()
    today_resp = await ac.get(
        f"/api/v1/admin/audit-logs?from_date={today_iso}&to_date={today_iso}",
        headers=headers,
    )
    assert today_resp.status_code == 200
    assert len(today_resp.json()) >= 2
