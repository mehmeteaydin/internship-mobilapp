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


def _load_rule_config(*, allow_saturday: bool = False) -> dict:
    fixture_path = REPO_ROOT / "assets" / "mock_data" / "active_rule_set_v3_1.json"
    raw = json.loads(fixture_path.read_text(encoding="utf-8"))
    cfg = raw["config_json"]
    cfg["period_overrides"] = []
    cfg["global_toggles"]["allow_saturday_workday"] = allow_saturday
    return cfg


@pytest_asyncio.fixture
async def calendar_api_env(tmp_path: Path):
    db_file = tmp_path / "calendar_api_test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(RagBase.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        await ensure_admin_user(
            session,
            email="komisyon.admin@univ.edu.tr",
            password="StrongPassword123!",
            full_name="Staj Komisyonu",
        )

    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        rate_limit_enabled=False,
        admin_jwt_secret="calendar-api-test-jwt-secret-min-32-bytes",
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
        auth_headers = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}
        yield ac, session_factory, auth_headers

    await engine.dispose()


@pytest.mark.asyncio
async def test_calendar_admin_endpoints_require_authentication(calendar_api_env) -> None:
    ac, _, _ = calendar_api_env
    for method, path, kwargs in [
        ("GET", "/api/v1/admin/academic-periods", {}),
        ("POST", "/api/v1/admin/academic-periods", {"json": {}}),
        ("GET", "/api/v1/admin/academic-periods/p1", {}),
        ("PATCH", "/api/v1/admin/academic-periods/p1", {"json": {}}),
        ("DELETE", "/api/v1/admin/academic-periods/p1", {}),
        ("GET", "/api/v1/admin/calendar-days", {}),
        ("POST", "/api/v1/admin/calendar-days", {"json": {}}),
        ("GET", "/api/v1/admin/calendar-days/d1", {}),
        ("PATCH", "/api/v1/admin/calendar-days/d1", {"json": {}}),
        ("DELETE", "/api/v1/admin/calendar-days/d1", {}),
    ]:
        resp = await ac.request(method, path, **kwargs)
        assert resp.status_code == 401
        assert resp.json()["code"] == "ADMIN_AUTH_REQUIRED"


@pytest.mark.asyncio
async def test_academic_periods_crud_uniqueness_and_audit_logs(calendar_api_env) -> None:
    ac, session_factory, auth_headers = calendar_api_env

    p1_payload = {
        "id": "Y2_SUM",
        "academic_year": "2026-2027",
        "academic_year_index": 2,
        "period_type": "SUM",
        "start_date": "2027-06-14",
        "end_date": "2027-09-10",
        "internship_start_date": "2027-06-21",
        "internship_end_date": "2027-09-04",
    }
    create_resp = await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json=p1_payload,
    )
    assert create_resp.status_code == 201
    assert create_resp.json()["id"] == "Y2_SUM"

    # Duplicate fails with 409
    dup_resp = await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json=p1_payload,
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["code"] == "ACADEMIC_PERIOD_ALREADY_EXISTS"

    # Patch updates internship_end_date
    patch_resp = await ac.patch(
        "/api/v1/admin/academic-periods/Y2_SUM",
        headers=auth_headers,
        json={"internship_end_date": "2027-09-03"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["internship_end_date"] == "2027-09-03"

    list_resp = await ac.get("/api/v1/admin/academic-periods", headers=auth_headers)
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    del_resp = await ac.delete("/api/v1/admin/academic-periods/Y2_SUM", headers=auth_headers)
    assert del_resp.status_code == 204

    get_missing = await ac.get("/api/v1/admin/academic-periods/Y2_SUM", headers=auth_headers)
    assert get_missing.status_code == 404
    assert get_missing.json()["code"] == "ACADEMIC_PERIOD_NOT_FOUND"

    async with session_factory() as session:
        actions = list(
            (
                await session.execute(
                    select(AuditLog.action).where(AuditLog.entity_type == "academic_periods")
                )
            )
            .scalars()
            .all()
        )
        assert actions == [
            "academic_period.created",
            "academic_period.updated",
            "academic_period.deleted",
        ]


@pytest.mark.asyncio
async def test_calendar_days_crud_uniqueness_and_audit_logs(calendar_api_env) -> None:
    ac, session_factory, auth_headers = calendar_api_env

    c_resp = await ac.post(
        "/api/v1/admin/calendar-days",
        headers=auth_headers,
        json={
            "date": "2027-07-15",
            "name": "Demokrasi ve Millî Birlik Günü",
            "day_type": "PUBLIC_HOLIDAY",
            "is_half_day": False,
            "is_workday_override": False,
            "source": "Resmî Gazete",
        },
    )
    assert c_resp.status_code == 201
    day_id = c_resp.json()["id"]

    # Duplicate date -> 409
    dup_resp = await ac.post(
        "/api/v1/admin/calendar-days",
        headers=auth_headers,
        json={
            "date": "2027-07-15",
            "name": "Başka Kayıt",
            "day_type": "PUBLIC_HOLIDAY",
            "source": "Test",
        },
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["code"] == "CALENDAR_DAY_ALREADY_EXISTS"

    patch_resp = await ac.patch(
        f"/api/v1/admin/calendar-days/{day_id}",
        headers=auth_headers,
        json={"name": "15 Temmuz Resmî Tatili"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["name"] == "15 Temmuz Resmî Tatili"

    list_year = await ac.get("/api/v1/admin/calendar-days?year=2027", headers=auth_headers)
    assert list_year.status_code == 200
    assert len(list_year.json()) == 1

    del_resp = await ac.delete(f"/api/v1/admin/calendar-days/{day_id}", headers=auth_headers)
    assert del_resp.status_code == 204

    async with session_factory() as session:
        actions = list(
            (
                await session.execute(
                    select(AuditLog.action).where(AuditLog.entity_type == "calendar_days")
                )
            )
            .scalars()
            .all()
        )
        assert actions == [
            "calendar_day.created",
            "calendar_day.updated",
            "calendar_day.deleted",
        ]


@pytest.mark.asyncio
async def test_calculate_dates_endpoint_uses_db_holidays_period_window_and_rule_toggles(
    calendar_api_env,
) -> None:
    ac, _, auth_headers = calendar_api_env

    # Seed Y2_SUM period and 2027-07-15 public holiday
    await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": "Y2_SUM",
            "academic_year": "2026-2027",
            "academic_year_index": 2,
            "period_type": "SUM",
            "start_date": "2027-06-14",
            "end_date": "2027-09-10",
            "internship_start_date": "2027-06-21",
            "internship_end_date": "2027-09-04",
        },
    )
    await ac.post(
        "/api/v1/admin/calendar-days",
        headers=auth_headers,
        json={
            "date": "2027-07-15",
            "name": "Demokrasi ve Millî Birlik Günü",
            "day_type": "PUBLIC_HOLIDAY",
            "source": "Resmî Gazete",
        },
    )

    # Publish rules with allow_saturday_workday=False
    d1 = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v3.1.0", "config_json": _load_rule_config(allow_saturday=False)},
    )
    r1_id = d1.json()["id"]
    await ac.post(
        f"/api/v1/admin/rules/{r1_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Komisyon", "lock_version": 1},
    )

    # 1) 5-day week excludes 2027-07-15 -> ends Monday 2027-07-19
    calc1 = await ac.post(
        "/api/v1/documents/calculate-dates",
        json={
            "start_date": "2027-06-21",
            "target_work_days": 20,
            "workday_mode": 6,
            "period_id": "Y2_SUM",
            "application_date": "2027-06-11",
        },
    )
    assert calc1.status_code == 200
    b1 = calc1.json()
    assert b1["end_date"] == "2027-07-19"
    assert b1["saturday_counted"] is False
    assert b1["outside_official_window"] is False
    assert len(b1["excluded_holidays"]) == 1

    # Late application (< 10 days before start) triggers non-blocking advance warning
    calc_late = await ac.post(
        "/api/v1/documents/calculate-dates",
        json={
            "start_date": "2027-06-21",
            "target_work_days": 20,
            "workday_mode": 5,
            "period_id": "Y2_SUM",
            "application_date": "2027-06-16",
        },
    )
    assert calc_late.status_code == 200
    assert any("en az 10 iş günü" in w for w in calc_late.json()["warnings"])

    # 2) Publish new rule version enabling Saturday workdays -> 6-day mode ends Tuesday 2027-07-13
    d2 = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v3.2.0", "config_json": _load_rule_config(allow_saturday=True)},
    )
    r2_id = d2.json()["id"]
    await ac.post(
        f"/api/v1/admin/rules/{r2_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Komisyon", "lock_version": 1},
    )

    calc2 = await ac.post(
        "/api/v1/documents/calculate-dates",
        json={
            "start_date": "2027-06-21",
            "target_work_days": 20,
            "workday_mode": 6,
            "period_id": "Y2_SUM",
        },
    )
    assert calc2.status_code == 200
    b2 = calc2.json()
    assert b2["saturday_counted"] is True
    assert b2["end_date"] == "2027-07-13"

    # 3) Outside official window triggers non-blocking warning
    calc_out = await ac.post(
        "/api/v1/documents/calculate-dates",
        json={
            "start_date": "2027-08-23",
            "target_work_days": 20,
            "workday_mode": 5,
            "period_id": "Y2_SUM",
        },
    )
    assert calc_out.status_code == 200
    assert calc_out.json()["outside_official_window"] is True
    assert calc_out.json()["warnings"]


@pytest.mark.asyncio
async def test_public_academic_periods_and_calendar_days_endpoints(calendar_api_env) -> None:
    ac, _, auth_headers = calendar_api_env

    await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": "Y2_SUM",
            "academic_year": "2026-2027",
            "academic_year_index": 2,
            "period_type": "SUM",
            "start_date": "2027-06-14",
            "end_date": "2027-09-10",
            "internship_start_date": "2027-06-21",
            "internship_end_date": "2027-09-04",
        },
    )
    await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": "Y3_SUM",
            "academic_year": "2027-2028",
            "academic_year_index": 3,
            "period_type": "SUM",
            "start_date": "2028-06-12",
            "end_date": "2028-09-08",
            "internship_start_date": "2028-06-19",
            "internship_end_date": "2028-09-01",
        },
    )
    await ac.post(
        "/api/v1/admin/calendar-days",
        headers=auth_headers,
        json={
            "date": "2027-07-15",
            "name": "Demokrasi ve Millî Birlik Günü",
            "day_type": "PUBLIC_HOLIDAY",
            "is_half_day": False,
            "is_workday_override": False,
            "source": "2429 Sayılı Kanun",
        },
    )

    periods_resp = await ac.get("/api/v1/academic-periods")
    assert periods_resp.status_code == 200
    assert len(periods_resp.json()) == 2

    filtered_periods = await ac.get("/api/v1/academic-periods?academic_year=2026-2027")
    assert filtered_periods.status_code == 200
    assert [item["id"] for item in filtered_periods.json()] == ["Y2_SUM"]

    days_resp = await ac.get("/api/v1/calendar-days?year=2027")
    assert days_resp.status_code == 200
    assert len(days_resp.json()) == 1
    assert days_resp.json()[0]["date"] == "2027-07-15"


@pytest.mark.asyncio
async def test_calculate_dates_excludes_seeded_2027_ramazan_and_kurban_bayrami(
    calendar_api_env,
    tmp_path: Path,
) -> None:
    from datetime import date

    from app.core.config import Settings
    from app.modules.academic_calendar.schemas import CalculateDatesRequest
    from app.modules.academic_calendar.service import AcademicCalendarService
    from scripts.seed_dev_data import seed_dev_data

    _, session_factory, _ = calendar_api_env
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        templates_storage_dir=str(tmp_path / "templates"),
        hmac_keys_json=json.dumps({"v1": "t10-test-hmac-secret-key-min-32-bytes!"}),
    )

    async with session_factory() as session:
        await seed_dev_data(
            session,
            settings,
            repo_root=REPO_ROOT,
            admin_email="t10.seed@erciyes.edu.tr",
            admin_password="StrongSeedPassword123!",
        )

        service = AcademicCalendarService(session)

        # Ramazan Bayramı 2027: Arefe 2027-03-08 (Mon, half-day override counted),
        # 1..3. Gün 2027-03-09..11 (Tue..Thu, excluded).
        # Mon 8 + Fri 12 + Mon 15 + Tue 16 + Wed 17 = 5 workdays.
        ramazan = await service.calculate_dates(
            CalculateDatesRequest(start_date=date(2027, 3, 8), target_work_days=5, workday_mode=5)
        )
        ramazan_excluded = {item.date for item in ramazan.excluded_holidays}
        assert {date(2027, 3, 9), date(2027, 3, 10), date(2027, 3, 11)}.issubset(ramazan_excluded)
        assert ramazan.end_date == date(2027, 3, 17)

        # Kurban Bayramı 2027: Arefe 2027-05-15 (Sat), 1. Gün 2027-05-16 (Sun),
        # 2..3. Gün 2027-05-17..18 (Mon..Tue, excluded), 4. Gün / 19 Mayıs 2027-05-19 (Wed, excluded).
        # Fri 14 + Thu 20 + Fri 21 + Mon 24 + Tue 25 = 5 workdays.
        kurban = await service.calculate_dates(
            CalculateDatesRequest(start_date=date(2027, 5, 14), target_work_days=5, workday_mode=5)
        )
        kurban_excluded = {item.date for item in kurban.excluded_holidays}
        assert {date(2027, 5, 17), date(2027, 5, 18), date(2027, 5, 19)}.issubset(kurban_excluded)
        assert kurban.end_date == date(2027, 5, 25)


@pytest.mark.asyncio
async def test_calculate_dates_horizon_covers_730_days(
    calendar_api_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import date

    from app.modules.academic_calendar import service as calendar_service_module
    from app.modules.academic_calendar.models import CalendarDay
    from app.modules.academic_calendar.schemas import CalculateDatesRequest
    from app.modules.academic_calendar.service import AcademicCalendarService

    _, session_factory, _ = calendar_api_env
    far_holiday = date(2027, 5, 17)  # 441 days after 2026-03-02 (> 400, <= 730)

    captured_holidays: list[date] = []
    real_calculate = calendar_service_module.calculate_internship_dates

    def _spy_calculate(*args, **kwargs):
        captured_holidays.extend(entry.date for entry in (kwargs.get("holidays") or []))
        return real_calculate(*args, **kwargs)

    monkeypatch.setattr(calendar_service_module, "calculate_internship_dates", _spy_calculate)

    async with session_factory() as session:
        session.add(
            CalendarDay(
                id="cal-horizon-test",
                date=far_holiday,
                name="Kurban Bayramı 2. Günü",
                day_type="PUBLIC_HOLIDAY",
                is_half_day=False,
                is_workday_override=False,
                source="Diyanet 2027 / Resmî Gazete",
            )
        )
        await session.commit()

        service = AcademicCalendarService(session)
        await service.calculate_dates(
            CalculateDatesRequest(start_date=date(2026, 3, 2), target_work_days=20, workday_mode=5)
        )

    assert far_holiday in captured_holidays
