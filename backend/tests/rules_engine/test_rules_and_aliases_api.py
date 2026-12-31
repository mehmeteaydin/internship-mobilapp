from __future__ import annotations

import json
import sys
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.core.database import get_db  # noqa: E402
from app.core.db_models import Base, RagBase  # noqa: E402
from app.core.rate_limit import InMemoryRateLimiter  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.admin_auth.bootstrap import ensure_admin_user  # noqa: E402
from app.modules.admin_auth.models import AuditLog  # noqa: E402
from app.modules.rag_assistant.deps import get_rag_db  # noqa: E402


def _load_fixture_config() -> dict:
    fixture_path = REPO_ROOT / "assets" / "mock_data" / "active_rule_set_v3_1.json"
    raw = json.loads(fixture_path.read_text(encoding="utf-8"))
    return raw["config_json"]


@pytest_asyncio.fixture
async def rules_api_env(tmp_path: Path):
    db_file = tmp_path / "rules_api_test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(RagBase.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        admin, _ = await ensure_admin_user(
            session,
            email="komisyon.admin@univ.edu.tr",
            password="StrongPassword123!",
            full_name="Staj Komisyonu",
        )

    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        rate_limit_enabled=False,
        admin_jwt_secret="rules-api-test-jwt-secret-min-32-bytes",
        cors_origins=["http://localhost:5173"],
    )
    app = create_app(settings, rate_limiter=InMemoryRateLimiter(max_requests=200))

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_rag_db] = _override_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
        login_resp = await ac.post(
            "/api/v1/admin/auth/login",
            json={"email": "komisyon.admin@univ.edu.tr", "password": "StrongPassword123!"},
        )
        assert login_resp.status_code == 200
        token = login_resp.json()["access_token"]
        yield ac, session_factory, admin, {"Authorization": f"Bearer {token}"}

    await engine.dispose()


@pytest.mark.asyncio
async def test_public_active_rules_and_flowchart_404_when_empty_and_200_when_published(
    rules_api_env,
) -> None:
    ac, _, _, auth_headers = rules_api_env

    empty_active = await ac.get("/api/v1/rules/active")
    assert empty_active.status_code == 404
    assert empty_active.json()["code"] == "ACTIVE_RULE_SET_NOT_FOUND"

    empty_flow = await ac.get("/api/v1/rules/active/flowchart")
    assert empty_flow.status_code == 404
    assert empty_flow.json()["code"] == "ACTIVE_RULE_SET_NOT_FOUND"

    # Create and publish v3.1.0
    draft_resp = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={
            "version_tag": "v3.1.0",
            "academic_year": "2026-2027",
            "effective_from": "2026-11-24",
            "config_json": _load_fixture_config(),
        },
    )
    assert draft_resp.status_code == 201
    draft_id = draft_resp.json()["id"]

    pub_resp = await ac.post(
        f"/api/v1/admin/rules/{draft_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Bölüm Staj Komisyonu (Karar 2026/01)", "lock_version": 1},
    )
    assert pub_resp.status_code == 200

    active_resp = await ac.get("/api/v1/rules/active")
    assert active_resp.status_code == 200
    body = active_resp.json()
    assert body["version_tag"] == "v3.1.0"
    assert body["status"] == "PUBLISHED"
    assert len(body["standard_matrix"]) == 9
    by_profile = {row["profile_id"]: row for row in body["standard_matrix"]}
    assert by_profile["P1_NO_ISG"]["overall_status"] == "NOT_ELIGIBLE"
    assert by_profile["P6_ISG2_Y3_SPRING"]["overall_status"] == "ELIGIBLE"

    flow_resp = await ac.get("/api/v1/rules/active/flowchart")
    assert flow_resp.status_code == 200
    flow = flow_resp.json()
    assert flow["rule_set_id"] == draft_id
    assert flow["version_tag"] == "v3.1.0"
    assert len(flow["nodes"]) == 13
    assert len(flow["edges"]) == 14
    assert flow["mermaid"].startswith("flowchart TD")


@pytest.mark.asyncio
async def test_admin_rules_and_aliases_require_authentication(rules_api_env) -> None:
    ac, _, _, _ = rules_api_env

    for method, path, kwargs in [
        ("GET", "/api/v1/admin/rules", {}),
        ("POST", "/api/v1/admin/rules", {"json": {"version_tag": "v1"}}),
        ("GET", "/api/v1/admin/rules/r1", {}),
        ("PATCH", "/api/v1/admin/rules/r1", {"json": {}}),
        ("DELETE", "/api/v1/admin/rules/r1", {}),
        ("POST", "/api/v1/admin/rules/r1/simulate", {}),
        ("POST", "/api/v1/admin/rules/r1/publish", {"json": {"approved_by": "X"}}),
        ("POST", "/api/v1/admin/rules/r1/rollback", {}),
        ("GET", "/api/v1/admin/course-aliases", {}),
        ("POST", "/api/v1/admin/course-aliases", {"json": {}}),
        ("GET", "/api/v1/admin/course-aliases/a1", {}),
        ("PATCH", "/api/v1/admin/course-aliases/a1", {"json": {}}),
        ("DELETE", "/api/v1/admin/course-aliases/a1", {}),
    ]:
        resp = await ac.request(method, path, **kwargs)
        assert resp.status_code == 401
        assert resp.json()["code"] == "ADMIN_AUTH_REQUIRED"


@pytest.mark.asyncio
async def test_rule_draft_lifecycle_optimistic_locking_simulate_publish_and_audit_logs(
    rules_api_env,
) -> None:
    ac, session_factory, admin, auth_headers = rules_api_env

    # 1) Create and publish baseline v3.1.0 (has Y2_SUM ISG1 REVIEW_REQUIRED override)
    base_create = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={
            "version_tag": "v3.1.0",
            "academic_year": "2026-2027",
            "effective_from": "2026-11-24",
            "config_json": _load_fixture_config(),
        },
    )
    assert base_create.status_code == 201
    base_id = base_create.json()["id"]

    base_pub = await ac.post(
        f"/api/v1/admin/rules/{base_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Komisyon 2026/01", "lock_version": 1},
    )
    assert base_pub.status_code == 200

    # 2) Duplicate version_tag rejected
    dup_create = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"source_id": base_id, "version_tag": "v3.1.0"},
    )
    assert dup_create.status_code == 409
    assert dup_create.json()["code"] == "RULE_VERSION_TAG_EXISTS"

    # 3) Create draft v3.2.0-draft cloning v3.1.0
    draft_create = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"source_id": base_id, "version_tag": "v3.2.0-draft"},
    )
    assert draft_create.status_code == 201
    draft = draft_create.json()
    draft_id = draft["id"]
    assert draft["status"] == "DRAFT"
    assert draft["lock_version"] == 1
    assert draft["created_by"] == admin.email

    # 4) Stale lock_version fails with 409 LOCK_VERSION_CONFLICT
    updated_cfg = _load_fixture_config()
    updated_cfg["period_overrides"] = []
    stale_patch = await ac.patch(
        f"/api/v1/admin/rules/{draft_id}",
        headers=auth_headers,
        json={"config_json": updated_cfg, "lock_version": 99},
    )
    assert stale_patch.status_code == 409
    assert stale_patch.json()["code"] == "LOCK_VERSION_CONFLICT"

    # 5) Valid PATCH increments lock_version to 2
    ok_patch = await ac.patch(
        f"/api/v1/admin/rules/{draft_id}",
        headers=auth_headers,
        json={"config_json": updated_cfg, "lock_version": 1},
    )
    assert ok_patch.status_code == 200
    assert ok_patch.json()["lock_version"] == 2
    assert ok_patch.json()["config_json"]["period_overrides"] == []

    # Re-sending old lock_version=1 now fails
    replay_patch = await ac.patch(
        f"/api/v1/admin/rules/{draft_id}",
        headers=auth_headers,
        json={"config_json": updated_cfg, "lock_version": 1},
    )
    assert replay_patch.status_code == 409
    assert replay_patch.json()["code"] == "LOCK_VERSION_CONFLICT"

    # 6) Simulate & diff against published v3.1.0
    sim_resp = await ac.post(f"/api/v1/admin/rules/{draft_id}/simulate", headers=auth_headers)
    assert sim_resp.status_code == 200
    sim = sim_resp.json()
    assert sim["baseline_rule_set_id"] == base_id
    assert sim["draft_rule_set_id"] == draft_id
    assert sim["summary"]["changed_profiles"] >= 2
    diffs_by_id = {d["profile_id"]: d for d in sim["profile_diffs"]}
    assert diffs_by_id["P4_ISG1_Y2_FALL"]["changed"] is True
    assert diffs_by_id["P4_ISG1_Y2_FALL"]["affected_periods"] == [
        {"period": "Y2_SUM", "before": "REVIEW_REQUIRED", "after": "ELIGIBLE"}
    ]

    # 7) Publish draft -> archives previous PUBLISHED version
    pub_resp = await ac.post(
        f"/api/v1/admin/rules/{draft_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Bölüm Staj Komisyonu (Karar 2026/02)", "lock_version": 2},
    )
    assert pub_resp.status_code == 200
    assert pub_resp.json()["status"] == "PUBLISHED"
    assert pub_resp.json()["approved_by"] == "Bölüm Staj Komisyonu (Karar 2026/02)"

    old_detail = await ac.get(f"/api/v1/admin/rules/{base_id}", headers=auth_headers)
    assert old_detail.status_code == 200
    assert old_detail.json()["status"] == "ARCHIVED"

    list_resp = await ac.get("/api/v1/admin/rules", headers=auth_headers)
    assert list_resp.status_code == 200
    assert list_resp.headers["X-Total-Count"] == "2"
    assert len(list_resp.json()) == 2

    # 8) Published rule set cannot be modified or deleted
    patch_pub = await ac.patch(
        f"/api/v1/admin/rules/{draft_id}",
        headers=auth_headers,
        json={"config_json": updated_cfg, "lock_version": 2},
    )
    assert patch_pub.status_code == 409
    assert patch_pub.json()["code"] == "RULE_NOT_DRAFT"

    del_pub = await ac.delete(f"/api/v1/admin/rules/{draft_id}", headers=auth_headers)
    assert del_pub.status_code == 409
    assert del_pub.json()["code"] == "RULE_NOT_DRAFT"

    # 9) Audit log entries verified
    async with session_factory() as session:
        actions = list(
            (await session.execute(select(AuditLog.action).where(AuditLog.entity_type == "rule_sets")))
            .scalars()
            .all()
        )
        assert "rule_set.draft_created" in actions
        assert "rule_set.draft_updated" in actions
        assert "rule_set.published" in actions


@pytest.mark.asyncio
async def test_draft_delete_succeeds_for_draft_and_rejects_published_or_archived(
    rules_api_env,
) -> None:
    ac, session_factory, _, auth_headers = rules_api_env

    draft_resp = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v3.9.0-temp", "config_json": _load_fixture_config()},
    )
    assert draft_resp.status_code == 201
    draft_id = draft_resp.json()["id"]

    del_resp = await ac.delete(f"/api/v1/admin/rules/{draft_id}", headers=auth_headers)
    assert del_resp.status_code == 204

    get_deleted = await ac.get(f"/api/v1/admin/rules/{draft_id}", headers=auth_headers)
    assert get_deleted.status_code == 404
    assert get_deleted.json()["code"] == "RULE_NOT_FOUND"

    async with session_factory() as session:
        del_logs = (
            await session.execute(
                select(AuditLog).where(
                    AuditLog.action == "rule_set.draft_deleted",
                    AuditLog.entity_id == draft_id,
                )
            )
        ).scalars().all()
        assert len(del_logs) == 1


@pytest.mark.asyncio
async def test_rollback_creates_new_published_version_without_mutating_history(
    rules_api_env,
) -> None:
    ac, session_factory, _, auth_headers = rules_api_env

    # Publish v1.0.0
    v1_cfg = _load_fixture_config()
    v1_resp = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v1.0.0", "config_json": v1_cfg},
    )
    v1_id = v1_resp.json()["id"]
    await ac.post(
        f"/api/v1/admin/rules/{v1_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Karar 1", "lock_version": 1},
    )

    # Create & publish v2.0.0 without overrides
    v2_cfg = _load_fixture_config()
    v2_cfg["period_overrides"] = []
    v2_resp = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v2.0.0", "config_json": v2_cfg},
    )
    v2_id = v2_resp.json()["id"]
    await ac.post(
        f"/api/v1/admin/rules/{v2_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Karar 2", "lock_version": 1},
    )

    # Create a draft to ensure rollback to a DRAFT is blocked
    temp_draft = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"source_id": v2_id, "version_tag": "v2.1.0-draft"},
    )
    temp_draft_id = temp_draft.json()["id"]
    bad_rb = await ac.post(f"/api/v1/admin/rules/{temp_draft_id}/rollback", headers=auth_headers)
    assert bad_rb.status_code == 409
    assert bad_rb.json()["code"] == "ROLLBACK_SOURCE_INVALID"

    # Rollback to archived v1.0.0 -> creates new PUBLISHED record v1.0.0-rb
    rb1 = await ac.post(f"/api/v1/admin/rules/{v1_id}/rollback", headers=auth_headers)
    assert rb1.status_code == 201
    rb1_data = rb1.json()
    assert rb1_data["id"] != v1_id
    assert rb1_data["version_tag"] == "v1.0.0-rb"
    assert rb1_data["status"] == "PUBLISHED"
    assert rb1_data["approved_by"] == "Rollback (v1.0.0)"
    assert len(rb1_data["config_json"]["period_overrides"]) == 1

    # Original v1.0.0 and previous v2.0.0 remain ARCHIVED in history
    v1_check = (await ac.get(f"/api/v1/admin/rules/{v1_id}", headers=auth_headers)).json()
    v2_check = (await ac.get(f"/api/v1/admin/rules/{v2_id}", headers=auth_headers)).json()
    assert v1_check["status"] == "ARCHIVED"
    assert v2_check["status"] == "ARCHIVED"

    # Second rollback to v1.0.0 generates unique v1.0.0-rb-2
    rb2 = await ac.post(f"/api/v1/admin/rules/{v1_id}/rollback", headers=auth_headers)
    assert rb2.status_code == 201
    assert rb2.json()["version_tag"] == "v1.0.0-rb-2"
    assert rb2.json()["status"] == "PUBLISHED"

    rb1_check = (await ac.get(f"/api/v1/admin/rules/{rb1_data['id']}", headers=auth_headers)).json()
    assert rb1_check["status"] == "ARCHIVED"

    async with session_factory() as session:
        rb_logs = (
            await session.execute(select(AuditLog).where(AuditLog.action == "rule_set.rolled_back"))
        ).scalars().all()
        assert len(rb_logs) == 2


@pytest.mark.asyncio
async def test_patch_draft_rejects_invalid_period_overrides_with_422(rules_api_env) -> None:
    ac, _, _, auth_headers = rules_api_env

    draft = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v3.5.0-draft", "config_json": _load_fixture_config()},
    )
    draft_id = draft.json()["id"]

    # Y1_SEM ELIGIBLE override rejected with 422
    bad_y1_cfg = _load_fixture_config()
    bad_y1_cfg["period_overrides"] = [
        {
            "override_id": "illegal-y1-sem",
            "profile_scope": "ALL",
            "academic_year_index": 1,
            "period_type": "SEM",
            "status": "ELIGIBLE",
            "reason": "Yasağı delme denemesi",
            "effective_from": "2026-11-24",
            "effective_until": None,
            "source_reference": "Karar",
        }
    ]
    r1 = await ac.patch(
        f"/api/v1/admin/rules/{draft_id}",
        headers=auth_headers,
        json={"config_json": bad_y1_cfg, "lock_version": 1},
    )
    assert r1.status_code == 422
    assert r1.json()["code"] == "VALIDATION_ERROR"

    # Overlapping overrides rejected with 422
    overlap_cfg = _load_fixture_config()
    overlap_cfg["period_overrides"].append(
        {
            "override_id": "committee-decision-2026-overlap",
            "profile_scope": "ISG1",
            "academic_year_index": 2,
            "period_type": "SUM",
            "status": "NOT_ELIGIBLE",
            "reason": "Çakışan kural",
            "effective_from": "2026-12-01",
            "effective_until": "2027-02-01",
            "source_reference": "Karar 2",
        }
    )
    r2 = await ac.patch(
        f"/api/v1/admin/rules/{draft_id}",
        headers=auth_headers,
        json={"config_json": overlap_cfg, "lock_version": 1},
    )
    assert r2.status_code == 422
    assert r2.json()["code"] == "VALIDATION_ERROR"

    # Lock version remained 1
    current = (await ac.get(f"/api/v1/admin/rules/{draft_id}", headers=auth_headers)).json()
    assert current["lock_version"] == 1


@pytest.mark.asyncio
async def test_course_aliases_crud_uniqueness_and_audit_logs(rules_api_env) -> None:
    ac, session_factory, admin, auth_headers = rules_api_env

    c1 = await ac.post(
        "/api/v1/admin/course-aliases",
        headers=auth_headers,
        json={
            "course_type": "ISG1",
            "course_code": "  isg103 ",
            "course_name_alias": "İş Sağlığı ve Güvenliği I",
        },
    )
    assert c1.status_code == 201
    a1 = c1.json()
    assert a1["course_code"] == "ISG103"
    assert a1["updated_by"] == admin.email

    # Duplicate (ISG1, ISG103) rejected with 409
    dup = await ac.post(
        "/api/v1/admin/course-aliases",
        headers=auth_headers,
        json={
            "course_type": "ISG1",
            "course_code": "ISG103",
            "course_name_alias": "Tekrar",
        },
    )
    assert dup.status_code == 409
    assert dup.json()["code"] == "COURSE_ALIAS_ALREADY_EXISTS"

    # Create ISG2 alias
    c2 = await ac.post(
        "/api/v1/admin/course-aliases",
        headers=auth_headers,
        json={
            "course_type": "ISG2",
            "course_code": "isg302",
            "course_name_alias": "İş Sağlığı ve Güvenliği II",
        },
    )
    assert c2.status_code == 201
    a2 = c2.json()

    # Filter by course_type
    list_isg1 = await ac.get("/api/v1/admin/course-aliases?course_type=ISG1", headers=auth_headers)
    assert list_isg1.status_code == 200
    assert [x["id"] for x in list_isg1.json()] == [a1["id"]]

    # Detail & 404
    detail = await ac.get(f"/api/v1/admin/course-aliases/{a1['id']}", headers=auth_headers)
    assert detail.status_code == 200
    missing = await ac.get("/api/v1/admin/course-aliases/missing-id", headers=auth_headers)
    assert missing.status_code == 404
    assert missing.json()["code"] == "COURSE_ALIAS_NOT_FOUND"

    # Patch deactivate & conflict check
    patch_conflict = await ac.patch(
        f"/api/v1/admin/course-aliases/{a2['id']}",
        headers=auth_headers,
        json={"course_type": "ISG1", "course_code": "ISG103"},
    )
    assert patch_conflict.status_code == 409
    assert patch_conflict.json()["code"] == "COURSE_ALIAS_ALREADY_EXISTS"

    patch_ok = await ac.patch(
        f"/api/v1/admin/course-aliases/{a1['id']}",
        headers=auth_headers,
        json={"is_active": False, "course_name_alias": "Güncel İSG 1"},
    )
    assert patch_ok.status_code == 200
    assert patch_ok.json()["is_active"] is False

    active_only = await ac.get("/api/v1/admin/course-aliases", headers=auth_headers)
    assert [x["id"] for x in active_only.json()] == [a2["id"]]

    with_inactive = await ac.get(
        "/api/v1/admin/course-aliases?include_inactive=true",
        headers=auth_headers,
    )
    assert len(with_inactive.json()) == 2

    # Delete
    del_resp = await ac.delete(f"/api/v1/admin/course-aliases/{a2['id']}", headers=auth_headers)
    assert del_resp.status_code == 204

    async with session_factory() as session:
        actions = list(
            (
                await session.execute(
                    select(AuditLog.action).where(AuditLog.entity_type == "course_aliases")
                )
            )
            .scalars()
            .all()
        )
        assert "course_alias.created" in actions
        assert "course_alias.updated" in actions
        assert "course_alias.deleted" in actions


@pytest.mark.asyncio
async def test_t09_publish_strips_draft_suffix_and_rejects_duplicate_version_tag(
    rules_api_env,
) -> None:
    ac, _, _, auth_headers = rules_api_env

    # First draft: v3.2.0-draft -> published becomes v3.2.0
    d1 = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v3.2.0-draft", "config_json": _load_fixture_config()},
    )
    assert d1.status_code == 201
    d1_id = d1.json()["id"]

    pub1 = await ac.post(
        f"/api/v1/admin/rules/{d1_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Staj Komisyonu", "lock_version": 1},
    )
    assert pub1.status_code == 200
    assert pub1.json()["version_tag"] == "v3.2.0"

    active = await ac.get("/api/v1/rules/active")
    assert active.status_code == 200
    assert active.json()["version_tag"] == "v3.2.0"

    # Second draft trying to strip to existing v3.2.0 -> 409 RULE_VERSION_ALREADY_EXISTS
    d2 = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v3.2.0-DRAFT", "config_json": _load_fixture_config()},
    )
    assert d2.status_code == 201
    d2_id = d2.json()["id"]

    pub2 = await ac.post(
        f"/api/v1/admin/rules/{d2_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Staj Komisyonu", "lock_version": 1},
    )
    assert pub2.status_code == 409
    assert pub2.json()["code"] == "RULE_VERSION_ALREADY_EXISTS"


@pytest.mark.asyncio
async def test_t09_publish_enforces_lock_version_conflict(rules_api_env) -> None:
    ac, _, _, auth_headers = rules_api_env
    cfg = _load_fixture_config()

    d = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v3.3.0-draft", "config_json": cfg},
    )
    assert d.status_code == 201
    rule_id = d.json()["id"]
    assert d.json()["lock_version"] == 1

    # Bump lock_version to 2 via PATCH
    patched = await ac.patch(
        f"/api/v1/admin/rules/{rule_id}",
        headers=auth_headers,
        json={"config_json": cfg, "lock_version": 1},
    )
    assert patched.status_code == 200
    assert patched.json()["lock_version"] == 2

    # Stale lock_version=1 publish -> 409 RULE_LOCK_CONFLICT
    stale_pub = await ac.post(
        f"/api/v1/admin/rules/{rule_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Staj Komisyonu", "lock_version": 1},
    )
    assert stale_pub.status_code == 409
    assert stale_pub.json()["code"] == "RULE_LOCK_CONFLICT"

    # Fresh lock_version=2 publish -> 200 and clean version_tag
    ok_pub = await ac.post(
        f"/api/v1/admin/rules/{rule_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Staj Komisyonu", "lock_version": 2},
    )
    assert ok_pub.status_code == 200
    assert ok_pub.json()["version_tag"] == "v3.3.0"
