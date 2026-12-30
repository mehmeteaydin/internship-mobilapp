from __future__ import annotations

import copy
import html
import json
import sys
from collections.abc import AsyncGenerator
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pymupdf
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.core.database import get_db  # noqa: E402
from app.core.db_models import Base, RagBase  # noqa: E402
from app.core.errors import ApiError  # noqa: E402
from app.core.hmac_tokens import verify_document_authorization_token  # noqa: E402
from app.core.rate_limit import InMemoryRateLimiter  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.admin_auth.bootstrap import ensure_admin_user  # noqa: E402
from app.modules.rag_assistant.deps import get_rag_db  # noqa: E402

TEST_HMAC_KEYS = {"v1": "api-test-hmac-secret-key-min-32-bytes!"}


def _load_clean_config() -> dict:
    fixture_path = REPO_ROOT / "assets" / "mock_data" / "active_rule_set_v3_1.json"
    raw = json.loads(fixture_path.read_text(encoding="utf-8"))
    cfg = raw["config_json"]
    cfg["period_overrides"] = []
    return cfg


def _make_pdf_bytes(lines: list[str]) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    body = "<br/>".join(html.escape(line) for line in lines)
    page.insert_htmlbox(pymupdf.Rect(36, 36, 560, 800), f"<p style='font-size:10pt'>{body}</p>")
    data = doc.tobytes()
    doc.close()
    return data


def _make_scanned_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.draw_rect(pymupdf.Rect(50, 50, 400, 600), color=(0, 0, 0), width=2)
    data = doc.tobytes()
    doc.close()
    return data


@pytest_asyncio.fixture
async def transcript_api_env(tmp_path: Path):
    db_file = tmp_path / "transcript_api_test.db"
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
        admin_jwt_secret="transcript-api-test-jwt-secret-min-32-bytes",
        hmac_active_kid="v1",
        hmac_keys_json=json.dumps(TEST_HMAC_KEYS),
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
        yield ac, auth_headers

    await engine.dispose()


async def _publish_default_rules(ac: AsyncClient, auth_headers: dict[str, str]) -> str:
    draft = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": "v3.1.0", "config_json": _load_clean_config()},
    )
    assert draft.status_code == 201
    rule_id = draft.json()["id"]
    pub = await ac.post(
        f"/api/v1/admin/rules/{rule_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Bölüm Staj Komisyonu", "lock_version": 1},
    )
    assert pub.status_code == 200
    return rule_id


async def _create_period(
    ac: AsyncClient,
    auth_headers: dict[str, str],
    period_id: str,
    *,
    starts_in: int = 30,
    ends_in: int = 120,
) -> None:
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
    start = (today + timedelta(days=starts_in)).isoformat()
    end = (today + timedelta(days=ends_in)).isoformat()
    resp = await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": period_id,
            "academic_year": "2026-2027",
            "academic_year_index": int(period_id[1]),
            "period_type": period_id[3:],
            "start_date": start,
            "end_date": end,
            "internship_start_date": start,
            "internship_end_date": end,
        },
    )
    assert resp.status_code == 201


async def _analyze_and_evaluate(
    ac: AsyncClient,
    lines: list[str],
    *,
    class_year: int | None = None,
) -> tuple[dict, dict]:
    analyzed = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("t.pdf", _make_pdf_bytes(lines), "application/pdf")},
        )
    ).json()
    confirmed = copy.deepcopy(analyzed["parser_snapshot"])
    if class_year is not None:
        confirmed["current_class_year"] = class_year
    resp = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": analyzed["parser_snapshot"],
            "confirmed_snapshot": confirmed,
            "transcript_analysis_token": analyzed["transcript_analysis_token"],
            "student_confirmed": True,
        },
    )
    assert resp.status_code == 200, resp.text
    return analyzed, resp.json()


_ISG2_PASSED_YEAR3 = ["6. Yarıyıl", "YZ 310 İş Sağlığı ve Güvenliği II 2 CB"]


@pytest.mark.asyncio
async def test_documents_limited_to_open_defined_periods_of_current_class(transcript_api_env) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)
    await _create_period(ac, auth_headers, "Y4_SEM", starts_in=-60, ends_in=-5)  # closed
    await _create_period(ac, auth_headers, "Y4_SUM")
    await _create_period(ac, auth_headers, "Y5_SUM")  # next class year
    # Y5_SEM is deliberately not defined in the calendar.

    _, ev = await _analyze_and_evaluate(
        ac, ["OBS Transkript Belgesi", "Sınıfı: 4", *_ISG2_PASSED_YEAR3]
    )
    assert {"Y4_SUM", "Y5_SEM", "Y5_SUM"} <= set(ev["eligible_period_ids"])
    assert ev["document_period_ids"] == ["Y4_SUM"]
    claims = verify_document_authorization_token(
        ev["document_authorization_token"], keys=TEST_HMAC_KEYS
    )
    assert claims.eligible_period_ids == ["Y4_SUM"]


@pytest.mark.asyncio
async def test_eligible_student_without_any_open_period_gets_guidance_not_token(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)
    _, ev = await _analyze_and_evaluate(
        ac, ["OBS Transkript Belgesi", "Sınıfı: 4", *_ISG2_PASSED_YEAR3]
    )
    assert ev["overall_status"] == "ELIGIBLE"
    assert ev["document_authorized"] is False
    assert ev["document_authorization_token"] is None
    assert "açık bir staj dönemi" in ev["commission_guidance"]


@pytest.mark.asyncio
async def test_only_server_computed_class_year_correction_keeps_document_right(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)
    for pid in ("Y3_SUM", "Y4_SUM", "Y5_SUM"):
        await _create_period(ac, auth_headers, pid)
    # Printed class year is 3, but the terms and document date say 4.
    lines = [
        "NOT DOKUM BELGESI (TRANSCRIPT) — https://www.turkiye.gov.tr/belge-dogrulama",
        "Belge Tarihi: 15.12.2026",
        "Sinifi / Donemi : 3. Sinif / 6 Donem",
        "2023-2024 Guz Donemi Dersin Statusu Ogretim Dili AKTS Not Puan Aciklama",
        "YZ 107 IS SAGLIGI VE GUVENLIGI I Z Tr. 2 0 2 AA 4.0",
        "2025-2026 Bahar Donemi Dersin Statusu Ogretim Dili AKTS Not Puan Aciklama",
        "YZ 310 IS SAGLIGI VE GUVENLIGI II Z Tr. 2 0 2 CB 3.0",
    ]
    analyzed, fixed = await _analyze_and_evaluate(ac, lines, class_year=4)
    assert analyzed["parser_snapshot"]["current_class_year"] == 3
    assert fixed["modified_fields"] == ["current_class_year"]
    assert fixed["student_declared"] is False
    assert fixed["document_period_ids"] == ["Y4_SUM"]
    assert fixed["document_authorized"] is True

    # Any other class year is still an unverified declaration.
    _, forged = await _analyze_and_evaluate(ac, lines, class_year=5)
    assert forged["student_declared"] is True
    assert forged["document_authorization_token"] is None


@pytest.mark.asyncio
async def test_end_to_end_analyze_and_evaluate_issues_valid_document_authorization_token(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    rule_id = await _publish_default_rules(ac, auth_headers)
    await _create_period(ac, auth_headers, "Y2_SEM", starts_in=5, ends_in=25)
    await _create_period(ac, auth_headers, "Y2_SUM")

    alias_resp = await ac.post(
        "/api/v1/admin/course-aliases",
        headers=auth_headers,
        json={
            "course_type": "ISG1",
            "course_code": "OISG101",
            "course_name_alias": "Özel İSG Dersi I",
        },
    )
    assert alias_resp.status_code == 201

    pdf_bytes = _make_pdf_bytes(
        [
            "e-Devlet Barkodlu Transkript Belgesi",
            "Sınıfı: 2",
            "1. Yarıyıl",
            "OISG101 Özel İSG Dersi I 2 AA",
        ]
    )
    analyze_resp = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("transkript.pdf", pdf_bytes, "application/pdf")},
    )
    assert analyze_resp.status_code == 200
    analyzed = analyze_resp.json()
    assert analyzed["source_format"] == "E_DEVLET"
    assert analyzed["parser_snapshot"]["isg1"]["course_code"] == "OISG101"
    assert analyzed["parser_snapshot"]["isg1"]["grade"] == "AA"
    assert analyzed["token_expires_in_seconds"] == 900

    eval_resp = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": analyzed["parser_snapshot"],
            "confirmed_snapshot": analyzed["parser_snapshot"],
            "transcript_analysis_token": analyzed["transcript_analysis_token"],
            "student_confirmed": True,
        },
    )
    assert eval_resp.status_code == 200
    evaluated = eval_resp.json()
    assert evaluated["rule_set_id"] == rule_id
    assert evaluated["rule_version"] == "v3.1.0"
    assert evaluated["overall_status"] == "ELIGIBLE"
    assert evaluated["student_declared"] is False
    assert evaluated["modified_fields"] == []
    assert evaluated["declaration_badge"] is None
    assert evaluated["document_authorized"] is True
    assert evaluated["document_token_expires_in_seconds"] == 600
    doc_token = evaluated["document_authorization_token"]
    assert doc_token

    # Verify issued document_authorization_token cryptographically
    claims = verify_document_authorization_token(
        doc_token,
        keys=TEST_HMAC_KEYS,
        active_rule_set_id=rule_id,
        active_rule_version="v3.1.0",
        requested_period_id="Y2_SUM",
    )
    assert "Y1_SUM" not in claims.eligible_period_ids
    assert "Y2_SEM" in claims.eligible_period_ids
    assert "Y2_SUM" in claims.eligible_period_ids
    assert "Y1_SEM" not in claims.eligible_period_ids

    with pytest.raises(ApiError) as forbidden_period:
        verify_document_authorization_token(
            doc_token,
            keys=TEST_HMAC_KEYS,
            active_rule_set_id=rule_id,
            active_rule_version="v3.1.0",
            requested_period_id="Y1_SEM",
        )
    assert forbidden_period.value.status_code == 403
    assert forbidden_period.value.code == "PERIOD_NOT_AUTHORIZED"

    with pytest.raises(ApiError) as changed_rule:
        verify_document_authorization_token(
            doc_token,
            keys=TEST_HMAC_KEYS,
            active_rule_set_id="new-rule-id",
            active_rule_version="v3.2.0",
            requested_period_id="Y2_SUM",
        )
    assert changed_rule.value.status_code == 409
    assert changed_rule.value.code == "RULE_VERSION_CHANGED"


@pytest.mark.asyncio
async def test_server_side_diff_blocks_client_tampering_even_with_forged_client_flags(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)

    pdf_bytes = _make_pdf_bytes(
        [
            "OBS Not Döküm Belgesi — Sınıf: 2",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 FF",
        ]
    )
    analyzed = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("transkript.pdf", pdf_bytes, "application/pdf")},
        )
    ).json()

    tampered_confirmed = copy.deepcopy(analyzed["parser_snapshot"])
    tampered_confirmed["isg1"]["grade"] = "AA"

    # Client injects forged flags attempting to claim no declaration and eligibility
    eval_resp = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": analyzed["parser_snapshot"],
            "confirmed_snapshot": tampered_confirmed,
            "transcript_analysis_token": analyzed["transcript_analysis_token"],
            "student_confirmed": True,
            "student_declared": False,
            "eligible": True,
            "verified": True,
        },
    )
    assert eval_resp.status_code == 200
    evaluated = eval_resp.json()
    assert evaluated["overall_status"] == "ELIGIBLE"
    assert evaluated["student_declared"] is True
    assert evaluated["modified_fields"] == ["isg1.grade"]
    assert evaluated["declaration_badge"] == "Öğrenci Beyanına Dayalı (Transkriptten Doğrulanmadı)"
    assert evaluated["document_authorized"] is False
    assert evaluated["document_authorization_token"] is None
    assert evaluated["commission_guidance"] is not None


@pytest.mark.asyncio
async def test_tampered_parser_snapshot_rejected_by_canonical_hash_binding(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)

    pdf_bytes = _make_pdf_bytes(
        [
            "OBS Transkript Belgesi — Sınıf: 2",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 FF",
        ]
    )
    analyzed = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("transkript.pdf", pdf_bytes, "application/pdf")},
        )
    ).json()

    forged_snapshot = copy.deepcopy(analyzed["parser_snapshot"])
    forged_snapshot["isg1"]["grade"] = "AA"

    eval_resp = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": forged_snapshot,
            "confirmed_snapshot": forged_snapshot,
            "transcript_analysis_token": analyzed["transcript_analysis_token"],
            "student_confirmed": True,
        },
    )
    assert eval_resp.status_code == 401
    assert eval_resp.json()["code"] == "TRANSCRIPT_TOKEN_INVALID"


@pytest.mark.asyncio
async def test_unconfirmed_student_does_not_receive_document_authorization_token(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)

    pdf_bytes = _make_pdf_bytes(
        [
            "e-Devlet Transkript Belgesi — Sınıf: 2",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 AA",
        ]
    )
    analyzed = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("transkript.pdf", pdf_bytes, "application/pdf")},
        )
    ).json()

    eval_resp = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": analyzed["parser_snapshot"],
            "confirmed_snapshot": analyzed["parser_snapshot"],
            "transcript_analysis_token": analyzed["transcript_analysis_token"],
            "student_confirmed": False,
        },
    )
    assert eval_resp.status_code == 200
    evaluated = eval_resp.json()
    assert evaluated["overall_status"] == "ELIGIBLE"
    assert evaluated["student_declared"] is False
    assert evaluated["document_authorized"] is False
    assert evaluated["document_authorization_token"] is None
    assert evaluated["commission_guidance"] is not None


@pytest.mark.asyncio
async def test_conditional_simulation_and_review_required_never_issue_document_token(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)

    # Conditional simulation
    in_progress_pdf = _make_pdf_bytes(
        [
            "OBS Transkript — Sınıf: 1",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 Devam Ediyor",
        ]
    )
    an1 = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("ip.pdf", in_progress_pdf, "application/pdf")},
        )
    ).json()
    ev1 = (
        await ac.post(
            "/api/v1/eligibility/evaluate",
            json={
                "parser_snapshot": an1["parser_snapshot"],
                "confirmed_snapshot": an1["parser_snapshot"],
                "transcript_analysis_token": an1["transcript_analysis_token"],
                "student_confirmed": True,
                "assume_in_progress_passed": True,
            },
        )
    ).json()
    assert ev1["overall_status"] == "CONDITIONAL_ELIGIBLE"
    assert ev1["document_authorized"] is False
    assert ev1["document_authorization_token"] is None
    assert ev1["commission_guidance"] is not None

    # Review required (DC)
    dc_pdf = _make_pdf_bytes(
        [
            "OBS Transkript — Sınıf: 2",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 DC",
        ]
    )
    an2 = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("dc.pdf", dc_pdf, "application/pdf")},
        )
    ).json()
    ev2 = (
        await ac.post(
            "/api/v1/eligibility/evaluate",
            json={
                "parser_snapshot": an2["parser_snapshot"],
                "confirmed_snapshot": an2["parser_snapshot"],
                "transcript_analysis_token": an2["transcript_analysis_token"],
                "student_confirmed": True,
            },
        )
    ).json()
    assert ev2["overall_status"] == "REVIEW_REQUIRED"
    assert ev2["document_authorized"] is False
    assert ev2["document_authorization_token"] is None
    assert ev2["commission_guidance"] is not None


@pytest.mark.asyncio
async def test_analyze_endpoint_rejects_scanned_corrupt_and_oversized_uploads(
    transcript_api_env,
) -> None:
    ac, _ = transcript_api_env

    # Scanned PDF -> 415 PDF_NO_TEXT_LAYER
    r_scan = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("scan.pdf", _make_scanned_pdf_bytes(), "application/pdf")},
    )
    assert r_scan.status_code == 415
    assert r_scan.json()["code"] == "PDF_NO_TEXT_LAYER"

    # Non-PDF bytes -> 415 INVALID_PDF_FILE
    r_bad = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("fake.pdf", b"plain text not a pdf", "application/pdf")},
    )
    assert r_bad.status_code == 415
    assert r_bad.json()["code"] == "INVALID_PDF_FILE"

    # > 5 MB upload -> 413 FILE_TOO_LARGE
    big_bytes = b"%PDF-1.4\n" + (b"0" * 5_242_881)
    r_big = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("huge.pdf", big_bytes, "application/pdf")},
    )
    assert r_big.status_code == 413
    assert r_big.json()["code"] == "FILE_TOO_LARGE"


@pytest.mark.asyncio
async def test_evaluate_returns_404_when_no_active_rule_set_published(
    transcript_api_env,
) -> None:
    ac, _ = transcript_api_env

    pdf_bytes = _make_pdf_bytes(
        [
            "e-Devlet Transkript Belgesi — Sınıf: 2",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 AA",
        ]
    )
    analyze_resp = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("transkript.pdf", pdf_bytes, "application/pdf")},
    )
    assert analyze_resp.status_code == 200
    analyzed = analyze_resp.json()

    eval_resp = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": analyzed["parser_snapshot"],
            "confirmed_snapshot": analyzed["parser_snapshot"],
            "transcript_analysis_token": analyzed["transcript_analysis_token"],
            "student_confirmed": True,
        },
    )
    assert eval_resp.status_code == 404
    assert eval_resp.json()["code"] == "ACTIVE_RULE_SET_NOT_FOUND"


@pytest.mark.asyncio
async def test_t02_past_periods_excluded_for_4th_year_isg2_student(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)
    await _create_period(ac, auth_headers, "Y4_SEM")

    pdf_bytes = _make_pdf_bytes(
        [
            "OBS Transkript Belgesi",
            "Sınıfı: 4",
            "6. Yarıyıl",
            "YZ 310 İş Sağlığı ve Güvenliği II 2 CB",
        ]
    )
    an = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("y4_isg2.pdf", pdf_bytes, "application/pdf")},
        )
    ).json()
    assert an["parser_snapshot"]["current_class_year"] == 4
    assert an["parser_snapshot"]["isg2"]["passed_academic_year_index"] == 3
    assert an["parser_snapshot"]["isg2"]["passed_term"] == "SPRING"

    ev_resp = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": an["parser_snapshot"],
            "confirmed_snapshot": an["parser_snapshot"],
            "transcript_analysis_token": an["transcript_analysis_token"],
            "student_confirmed": True,
        },
    )
    assert ev_resp.status_code == 200
    ev = ev_resp.json()
    assert ev["overall_status"] == "ELIGIBLE"
    assert ev["document_authorized"] is True
    assert "Y3_SUM" not in ev["eligible_period_ids"]
    assert "Y4_SEM" in ev["eligible_period_ids"]

    by_id = {p["period_id"]: p for p in ev["periods"]}
    assert by_id["Y3_SUM"]["status"] == "NOT_ELIGIBLE"
    assert "geçmişte kaldı" in by_id["Y3_SUM"]["reason"]

    claims = verify_document_authorization_token(
        ev["document_authorization_token"],
        keys=TEST_HMAC_KEYS,
    )
    assert "Y3_SUM" not in claims.eligible_period_ids
    assert "Y4_SEM" in claims.eligible_period_ids


@pytest.mark.asyncio
async def test_t02_4th_year_with_only_y1_isg1_gets_no_eligible_periods_and_no_token(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)

    pdf_bytes = _make_pdf_bytes(
        [
            "e-Devlet Barkodlu Transkript Belgesi",
            "Sınıfı: 4",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 AA",
        ]
    )
    an = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("y4_isg1.pdf", pdf_bytes, "application/pdf")},
        )
    ).json()

    ev_resp = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": an["parser_snapshot"],
            "confirmed_snapshot": an["parser_snapshot"],
            "transcript_analysis_token": an["transcript_analysis_token"],
            "student_confirmed": True,
        },
    )
    assert ev_resp.status_code == 200
    ev = ev_resp.json()
    assert ev["eligible_period_ids"] == []
    assert ev["overall_status"] == "NOT_ELIGIBLE"
    assert ev["document_authorized"] is False
    assert ev["document_authorization_token"] is None


@pytest.mark.asyncio
async def test_t02_same_class_year_closed_window_excluded_from_db_periods(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)

    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
    p_closed = await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": "Y4_SEM",
            "academic_year": "2026-2027",
            "academic_year_index": 4,
            "period_type": "SEM",
            "start_date": (today - timedelta(days=120)).isoformat(),
            "end_date": (today - timedelta(days=10)).isoformat(),
            "internship_start_date": (today - timedelta(days=90)).isoformat(),
            "internship_end_date": (today - timedelta(days=5)).isoformat(),
        },
    )
    assert p_closed.status_code == 201
    p_open = await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": "Y4_SUM",
            "academic_year": "2026-2027",
            "academic_year_index": 4,
            "period_type": "SUM",
            "start_date": (today + timedelta(days=30)).isoformat(),
            "end_date": (today + timedelta(days=120)).isoformat(),
            "internship_start_date": (today + timedelta(days=35)).isoformat(),
            "internship_end_date": (today + timedelta(days=100)).isoformat(),
        },
    )
    assert p_open.status_code == 201

    pdf_bytes = _make_pdf_bytes(
        [
            "OBS Transkript Belgesi",
            "Sınıfı: 4",
            "6. Yarıyıl",
            "YZ 310 İş Sağlığı ve Güvenliği II 2 CB",
        ]
    )
    an = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("y4_closed.pdf", pdf_bytes, "application/pdf")},
        )
    ).json()

    ev = (
        await ac.post(
            "/api/v1/eligibility/evaluate",
            json={
                "parser_snapshot": an["parser_snapshot"],
                "confirmed_snapshot": an["parser_snapshot"],
                "transcript_analysis_token": an["transcript_analysis_token"],
                "student_confirmed": True,
            },
        )
    ).json()
    by_id = {p["period_id"]: p for p in ev["periods"]}
    assert by_id["Y4_SEM"]["status"] == "NOT_ELIGIBLE"
    assert "Y4_SEM" not in ev["eligible_period_ids"]
    assert by_id["Y4_SUM"]["status"] == "ELIGIBLE"
    assert "Y4_SUM" in ev["eligible_period_ids"]


@pytest.mark.asyncio
async def test_t02_target_periods_validation_rejects_over_20_and_bad_format(
    transcript_api_env,
) -> None:
    ac, auth_headers = transcript_api_env
    await _publish_default_rules(ac, auth_headers)

    pdf_bytes = _make_pdf_bytes(
        [
            "e-Devlet Barkodlu Transkript Belgesi",
            "Sınıfı: 2",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 AA",
        ]
    )
    an = (
        await ac.post(
            "/api/v1/transcript/analyze",
            files={"file": ("target_val.pdf", pdf_bytes, "application/pdf")},
        )
    ).json()

    too_many = [f"Y{i}_SEM" for i in range(1, 11)] + [f"Y{i}_SUM" for i in range(1, 11)] + ["Y1_SEM"]
    assert len(too_many) == 21
    r_21 = await ac.post(
        "/api/v1/eligibility/evaluate",
        json={
            "parser_snapshot": an["parser_snapshot"],
            "confirmed_snapshot": an["parser_snapshot"],
            "transcript_analysis_token": an["transcript_analysis_token"],
            "student_confirmed": True,
            "target_periods": too_many,
        },
    )
    assert r_21.status_code == 422

    for bad in ("Y0_SEM", "Y11_SUM", "WINTER_2027"):
        r_bad = await ac.post(
            "/api/v1/eligibility/evaluate",
            json={
                "parser_snapshot": an["parser_snapshot"],
                "confirmed_snapshot": an["parser_snapshot"],
                "transcript_analysis_token": an["transcript_analysis_token"],
                "student_confirmed": True,
                "target_periods": [bad],
            },
        )
        assert r_bad.status_code == 422, f"Expected 422 for {bad}, got {r_bad.status_code}"


@pytest.mark.asyncio
async def test_t06_rejects_control_form_and_random_pdf_with_422_not_a_transcript(
    transcript_api_env,
) -> None:
    ac, _ = transcript_api_env

    control_pdf = (REPO_ROOT / "assets" / "templates" / "staj_basvuru_kontrol_formu.pdf").read_bytes()
    r_ctrl = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("kontrol.pdf", control_pdf, "application/pdf")},
    )
    assert r_ctrl.status_code == 422
    assert r_ctrl.json()["code"] == "NOT_A_TRANSCRIPT"
    assert "transcript_analysis_token" not in r_ctrl.json()

    random_pdf = _make_pdf_bytes(
        [
            "Staj Başvuru Dilekçesi",
            "Kayseri, 2026",
            "Bu belge yalnızca rastgele açıklama metni içerir.",
            "Please observe all office safety guidelines.",
        ]
    )
    r_rand = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("rastgele.pdf", random_pdf, "application/pdf")},
    )
    assert r_rand.status_code == 422
    assert r_rand.json()["code"] == "NOT_A_TRANSCRIPT"
    assert "transcript_analysis_token" not in r_rand.json()


@pytest.mark.asyncio
async def test_t06_accepts_recognized_transcript_without_isg_courses(
    transcript_api_env,
) -> None:
    ac, _ = transcript_api_env

    first_year_pdf = _make_pdf_bytes(
        [
            "ERCIYES UNIVERSITESI NOT DOKUM BELGESI",
            "Sınıfı: 1",
            "1. Yarıyıl",
            "MAT 101 Matematik I 4 AA",
            "FIZ 101 Fizik I 4 BB",
        ]
    )
    resp = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("birinci_sinif.pdf", first_year_pdf, "application/pdf")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["source_format"] == "OBS"
    assert body["parser_snapshot"]["isg1"]["detected"] is False
    assert body["parser_snapshot"]["isg2"]["detected"] is False
    assert body["transcript_analysis_token"]


@pytest.mark.asyncio
async def test_t08_pdf_page_limit_rejects_excessive_pages(transcript_api_env) -> None:
    ac, _ = transcript_api_env

    doc = pymupdf.open()
    for i in range(25):
        page = doc.new_page()
        page.insert_text((36, 72), f"ERCIYES UNIVERSITESI NOT DOKUM BELGESI Sayfa {i + 1}")
    many_pages_pdf = doc.tobytes()
    doc.close()

    resp = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("25sayfa.pdf", many_pages_pdf, "application/pdf")},
    )
    assert resp.status_code == 422
    assert resp.json()["code"] == "PDF_TOO_MANY_PAGES"


@pytest.mark.asyncio
async def test_t08_pdf_parse_timeout_returns_504(tmp_path: Path, monkeypatch) -> None:
    import time

    from app.modules.transcript_parser import service as tp_service

    db_file = tmp_path / "t08_timeout.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(RagBase.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        rate_limit_enabled=False,
        admin_jwt_secret="t08-parse-timeout-jwt-secret-min-32b!",
        hmac_active_kid="v1",
        hmac_keys_json=json.dumps(TEST_HMAC_KEYS),
        pdf_parse_timeout_seconds=0.05,
    )
    app = create_app(settings, rate_limiter=InMemoryRateLimiter(max_requests=200))

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_rag_db] = _override_get_db

    def _slow_parse(*args, **kwargs):
        time.sleep(0.3)
        raise AssertionError("Should have timed out before returning")

    monkeypatch.setattr(tp_service, "parse_transcript_pdf", _slow_parse)

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
            pdf_bytes = _make_pdf_bytes(["OBS Transkript Belgesi", "Sınıfı: 2"])
            resp = await ac.post(
                "/api/v1/transcript/analyze",
                files={"file": ("slow.pdf", pdf_bytes, "application/pdf")},
            )
            assert resp.status_code == 504
            assert resp.json()["code"] == "PDF_PARSE_TIMEOUT"
    finally:
        await engine.dispose()
