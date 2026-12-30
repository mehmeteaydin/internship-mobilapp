from __future__ import annotations

import asyncio
import copy
import html
import io
import json
import sys
from collections.abc import AsyncGenerator
from datetime import date
from pathlib import Path

import pymupdf
import pytest
import pytest_asyncio
from docx import Document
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
from app.core.hmac_tokens import issue_document_authorization_token  # noqa: E402
from app.core.rate_limit import InMemoryRateLimiter  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.admin_auth.bootstrap import ensure_admin_user  # noqa: E402
from app.modules.admin_auth.models import AuditLog  # noqa: E402
from app.modules.doc_generator.renderer import extract_docx_placeholders  # noqa: E402
from app.modules.rag_assistant.deps import get_rag_db  # noqa: E402
from tests.doc_generator.test_renderer_unit import (  # noqa: E402
    _make_default_template_docx_bytes,
    _make_synthetic_erciyes_control_pdf,
)

TEST_HMAC_KEYS = {"v1": "doc-gen-api-test-hmac-secret-32-bytes!"}


def _load_clean_rule_config() -> dict:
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


def _make_invalid_placeholder_docx() -> bytes:
    doc = Document()
    doc.add_paragraph("Eksik alanlı şablon: {{student_name}}")
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _base_generate_payload(token: str | None, *, period_id: str = "Y2_SUM") -> dict:
    return {
        "document_authorization_token": token,
        "period_id": period_id,
        "template_key": "internship_application_form",
        "output_format": "docx",
        "student_name": "Ahmet Mehmet Öztürk",
        "student_no": "2301020099",
        "department": "Yazılım Mühendisliği",
        "class_year": 2,
        "phone": "+90 555 222 33 44",
        "email": "ahmet.ozturk@ogrenci.univ.edu.tr",
        "address": "Kampüs Cad. No:1 Ankara",
        "period_name": "2. Sınıf Yaz Stajı",
        "start_date": "2026-07-06",
        "end_date": "2026-07-31",
        "work_days": 20,
        "workday_mode": "5_DAYS",
        "company_name": "Gelişim Teknoloji A.Ş.",
        "company_tax_no": "9876543210",
        "company_phone": "+90 312 999 88 77",
        "company_email": "staj@gelisimtek.example",
        "company_address": "Teknopark Cad. No:12 Ankara",
        "supervisor_name": "Prof. Dr. Fatma Demir",
        "application_date": "2026-06-20",
        "tc_kimlik_masked": "34*******12",
        "notes": "İş yeri bilgileri doğrulandı.",
        # Client spoofing attempt — must be ignored by backend:
        "rule_version": "v99.9.9-spoofed",
        "eligible": True,
    }


@pytest_asyncio.fixture
async def doc_api_env(tmp_path: Path):
    db_file = tmp_path / "doc_api_test.db"
    templates_dir = tmp_path / "templates_storage"
    tmpfs_dir = tmp_path / "tmpfs_docs"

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
        admin_jwt_secret="doc-api-test-jwt-secret-min-32-bytes",
        hmac_active_kid="v1",
        hmac_keys_json=json.dumps(TEST_HMAC_KEYS),
        templates_storage_dir=str(templates_dir),
        tmpfs_dir=str(tmpfs_dir),
        max_upload_bytes=1_048_576,
        cors_origins=["http://localhost:5173"],
    )
    app = create_app(settings, rate_limiter=InMemoryRateLimiter(max_requests=300))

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
        yield ac, auth_headers, session_factory, templates_dir, tmpfs_dir

    await engine.dispose()


async def _ensure_y2_summer_2026(ac: AsyncClient, auth_headers: dict[str, str]) -> None:
    resp = await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": "Y2_SUM",
            "academic_year": "2025-2026",
            "academic_year_index": 2,
            "period_type": "SUM",
            "start_date": "2026-06-15",
            "end_date": "2026-09-11",
            "internship_start_date": "2026-06-22",
            "internship_end_date": "2026-09-04",
        },
    )
    assert resp.status_code in (201, 409)


async def _publish_rule_set(ac: AsyncClient, auth_headers: dict[str, str], version_tag: str) -> str:
    draft = await ac.post(
        "/api/v1/admin/rules",
        headers=auth_headers,
        json={"version_tag": version_tag, "config_json": _load_clean_rule_config()},
    )
    assert draft.status_code == 201
    rule_id = draft.json()["id"]
    pub = await ac.post(
        f"/api/v1/admin/rules/{rule_id}/publish",
        headers=auth_headers,
        json={"approved_by": "Bölüm Staj Komisyonu", "lock_version": 1},
    )
    assert pub.status_code == 200
    await _ensure_y2_summer_2026(ac, auth_headers)
    return rule_id


async def _upload_and_activate_official_template(
    ac: AsyncClient,
    auth_headers: dict[str, str],
    *,
    version: str = "3.1.0",
) -> dict:
    docx_bytes = _make_default_template_docx_bytes()
    # Omit template_key deliberately to verify TemplatesPage.tsx default handling.
    upload_resp = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "Zorunlu Staj Başvuru Formu", "version": version},
        files={
            "file": (
                f"staj_basvuru_{version}.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload_resp.status_code == 201
    created = upload_resp.json()
    act_resp = await ac.patch(
        f"/api/v1/admin/templates/{created['id']}/activate",
        headers=auth_headers,
    )
    assert act_resp.status_code == 200
    return act_resp.json()


@pytest.mark.asyncio
async def test_admin_templates_endpoints_require_authentication(doc_api_env) -> None:
    ac, _, _, _, _ = doc_api_env
    assert (await ac.get("/api/v1/admin/templates")).status_code == 401
    assert (
        await ac.post(
            "/api/v1/admin/templates",
            data={"name": "Test", "version": "1.0.0"},
            files={"file": ("t.docx", _make_default_template_docx_bytes(), "application/octet-stream")},
        )
    ).status_code == 401
    assert (await ac.patch("/api/v1/admin/templates/some-id/activate")).status_code == 401
    assert (await ac.delete("/api/v1/admin/templates/some-id")).status_code == 401


@pytest.mark.asyncio
async def test_admin_template_lifecycle_upload_activate_checksum_and_soft_archive(
    doc_api_env,
) -> None:
    ac, auth_headers, session_factory, templates_dir, _ = doc_api_env
    official_bytes = _make_default_template_docx_bytes()

    # Invalid placeholder docx rejected with 422
    bad_placeholder_resp = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "Eksik Şablon", "version": "1.0.0"},
        files={"file": ("eksik.docx", _make_invalid_placeholder_docx(), "application/octet-stream")},
    )
    assert bad_placeholder_resp.status_code == 422
    assert bad_placeholder_resp.json()["code"] == "TEMPLATE_PLACEHOLDERS_INVALID"

    # Non-DOCX rejected with 415
    non_docx_resp = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "PDF Olmaz", "version": "1.0.0"},
        files={"file": ("sahte.pdf", b"%PDF-1.4 fake", "application/pdf")},
    )
    assert non_docx_resp.status_code == 415
    assert non_docx_resp.json()["code"] == "INVALID_DOCX_TEMPLATE"

    # Oversized upload rejected with 413
    oversized_resp = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "Büyük Dosya", "version": "1.0.0"},
        files={"file": ("big.docx", b"x" * (1_048_576 + 100), "application/octet-stream")},
    )
    assert oversized_resp.status_code == 413
    assert oversized_resp.json()["code"] == "FILE_TOO_LARGE"

    # Upload v3.1.0 -> initially inactive
    up_v1 = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "Zorunlu Staj Başvuru Formu", "version": "3.1.0"},
        files={"file": ("staj_v3_1.docx", official_bytes, "application/octet-stream")},
    )
    assert up_v1.status_code == 201
    tpl1 = up_v1.json()
    assert tpl1["template_key"] == "internship_application_form"
    assert tpl1["is_active"] is False
    assert tpl1["checksum"].startswith("sha256:")
    assert len(tpl1["placeholders_json"]) >= 20

    # Duplicate (template_key, version) rejected -> 409
    dup_resp = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "Tekrar", "version": "3.1.0"},
        files={"file": ("staj_v3_1.docx", official_bytes, "application/octet-stream")},
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["code"] == "TEMPLATE_VERSION_EXISTS"

    # Detail & Download verify exact bytes
    detail = await ac.get(f"/api/v1/admin/templates/{tpl1['id']}", headers=auth_headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == tpl1["id"]

    download = await ac.get(f"/api/v1/admin/templates/{tpl1['id']}/download", headers=auth_headers)
    assert download.status_code == 200
    assert download.content == official_bytes

    # Activate v3.1.0
    act_v1 = await ac.patch(f"/api/v1/admin/templates/{tpl1['id']}/activate", headers=auth_headers)
    assert act_v1.status_code == 200
    assert act_v1.json()["is_active"] is True

    # Active template cannot be archived -> 409 ACTIVE_TEMPLATE_CANNOT_ARCHIVE
    arch_active = await ac.delete(f"/api/v1/admin/templates/{tpl1['id']}", headers=auth_headers)
    assert arch_active.status_code == 409
    assert arch_active.json()["code"] == "ACTIVE_TEMPLATE_CANNOT_ARCHIVE"

    # Upload v3.2.0 and activate atomically -> swaps v3.1.0 off cleanly
    up_v2 = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "Zorunlu Staj Başvuru Formu v3.2", "version": "3.2.0"},
        files={"file": ("staj_v3_2.docx", official_bytes, "application/octet-stream")},
    )
    assert up_v2.status_code == 201
    tpl2 = up_v2.json()

    act_v2 = await ac.patch(f"/api/v1/admin/templates/{tpl2['id']}/activate", headers=auth_headers)
    assert act_v2.status_code == 200
    assert act_v2.json()["is_active"] is True

    listed = (await ac.get("/api/v1/admin/templates", headers=auth_headers)).json()
    active_ids = [item["id"] for item in listed if item["is_active"]]
    assert active_ids == [tpl2["id"]]

    # Now v3.1.0 is inactive -> soft archive succeeds (204)
    arch_v1 = await ac.delete(f"/api/v1/admin/templates/{tpl1['id']}", headers=auth_headers)
    assert arch_v1.status_code == 204

    listed_after_archive = (await ac.get("/api/v1/admin/templates", headers=auth_headers)).json()
    assert [item["id"] for item in listed_after_archive] == [tpl2["id"]]

    listed_with_archived = (
        await ac.get("/api/v1/admin/templates?include_archived=true", headers=auth_headers)
    ).json()
    assert len(listed_with_archived) == 2

    # Archived template cannot be activated -> 409 TEMPLATE_ARCHIVED
    reactivate_archived = await ac.patch(
        f"/api/v1/admin/templates/{tpl1['id']}/activate",
        headers=auth_headers,
    )
    assert reactivate_archived.status_code == 409
    assert reactivate_archived.json()["code"] == "TEMPLATE_ARCHIVED"

    # Upload v3.3.0 and tamper its file on disk -> activate detects checksum mismatch (409)
    up_v3 = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "Kurcalanmış Şablon", "version": "3.3.0"},
        files={"file": ("staj_v3_3.docx", official_bytes, "application/octet-stream")},
    )
    tpl3 = up_v3.json()
    (templates_dir / tpl3["file_path"]).write_bytes(b"corrupted-by-disk-tamper")

    tamper_act = await ac.patch(f"/api/v1/admin/templates/{tpl3['id']}/activate", headers=auth_headers)
    assert tamper_act.status_code == 409
    assert tamper_act.json()["code"] == "TEMPLATE_CHECKSUM_MISMATCH"

    # Verify audit trail entries were written
    async with session_factory() as session:
        actions = list(
            (await session.execute(select(AuditLog.action).order_by(AuditLog.created_at))).scalars().all()
        )
    assert "template.uploaded" in actions
    assert "template.activated" in actions
    assert "template.archived" in actions


@pytest.mark.asyncio
async def test_end_to_end_student_pipeline_generates_docx_and_pdf_with_zero_retention(
    doc_api_env,
    monkeypatch,
) -> None:
    ac, auth_headers, _, _, tmpfs_dir = doc_api_env
    # Pin "today" to the application date used below so the summer 2026 window is still open.
    monkeypatch.setattr(
        "app.modules.transcript_parser.service.istanbul_today", lambda: date(2026, 6, 20)
    )
    await _publish_rule_set(ac, auth_headers, "v3.1.0")
    await _upload_and_activate_official_template(ac, auth_headers, version="3.1.0")

    pdf_transcript = _make_pdf_bytes(
        [
            "e-Devlet Barkodlu Transkript Belgesi",
            "Sınıfı: 2",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 AA",
        ]
    )
    analyze_resp = await ac.post(
        "/api/v1/transcript/analyze",
        files={"file": ("transkript.pdf", pdf_transcript, "application/pdf")},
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
    assert eval_resp.status_code == 200
    evaluated = eval_resp.json()
    doc_token = evaluated["document_authorization_token"]
    assert evaluated["document_authorized"] is True
    assert doc_token

    # 1. Generate DOCX in RAM
    docx_payload = _base_generate_payload(doc_token, period_id="Y2_SUM")
    docx_resp = await ac.post("/api/v1/documents/generate", json=docx_payload)
    assert docx_resp.status_code == 200
    assert (
        docx_resp.headers["content-type"]
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    assert docx_resp.headers["cache-control"] == "no-store"
    assert "staj_basvuru_Y2_SUM.docx" in docx_resp.headers["content-disposition"]

    assert extract_docx_placeholders(docx_resp.content) == []
    rendered_doc = Document(io.BytesIO(docx_resp.content))
    header_text = "\n".join(p.text for p in rendered_doc.sections[0].header.paragraphs)
    assert "v3.1.0" in header_text
    assert "v99.9.9-spoofed" not in header_text

    # 2. Generate PDF via LibreOffice in tmpfs (passing token in header)
    pdf_payload = copy.deepcopy(docx_payload)
    pdf_payload["document_authorization_token"] = None
    pdf_payload["output_format"] = "pdf"
    pdf_resp = await ac.post(
        "/api/v1/documents/generate",
        json=pdf_payload,
        headers={"X-Document-Authorization": doc_token},
    )
    assert pdf_resp.status_code == 200
    assert pdf_resp.headers["content-type"] == "application/pdf"
    assert pdf_resp.headers["cache-control"] == "no-store"
    assert "staj_basvuru_Y2_SUM.pdf" in pdf_resp.headers["content-disposition"]
    assert pdf_resp.content.startswith(b"%PDF-")

    # Zero-Retention check on tmpfs directory
    assert list(tmpfs_dir.iterdir()) == []

    pdf_doc = pymupdf.open(stream=pdf_resp.content, filetype="pdf")
    try:
        pdf_text = "\n".join(page.get_text("text") for page in pdf_doc)
    finally:
        pdf_doc.close()

    assert "2301020099" in pdf_text
    assert "9876543210" in pdf_text
    assert "v3.1.0" in pdf_text


@pytest.mark.asyncio
async def test_document_generate_security_rejections(doc_api_env) -> None:
    ac, auth_headers, _, _, _ = doc_api_env
    rule_v1_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")

    valid_token = issue_document_authorization_token(
        analysis_hash="abc123",
        rule_set_id=rule_v1_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y1_SUM", "Y2_SUM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )

    # 0. Missing active template -> 404 ACTIVE_TEMPLATE_NOT_FOUND
    no_tpl_resp = await ac.post(
        "/api/v1/documents/generate",
        json=_base_generate_payload(valid_token, period_id="Y2_SUM"),
    )
    assert no_tpl_resp.status_code == 404
    assert no_tpl_resp.json()["code"] == "ACTIVE_TEMPLATE_NOT_FOUND"

    await _upload_and_activate_official_template(ac, auth_headers, version="3.1.0")

    # 1. Missing token -> 401 DOCUMENT_AUTHORIZATION_INVALID
    missing_resp = await ac.post("/api/v1/documents/generate", json=_base_generate_payload(None))
    assert missing_resp.status_code == 401
    assert missing_resp.json()["code"] == "DOCUMENT_AUTHORIZATION_INVALID"

    # 2. Forged token -> 401 DOCUMENT_AUTHORIZATION_INVALID
    forged_resp = await ac.post(
        "/api/v1/documents/generate",
        json=_base_generate_payload("eyJhbGciOiJub25lIn0.eyJmb3JnZWQiOnRydWV9.bad"),
    )
    assert forged_resp.status_code == 401
    assert forged_resp.json()["code"] == "DOCUMENT_AUTHORIZATION_INVALID"

    # 3. Unauthorized period (Y1_SEM) -> 403 PERIOD_NOT_AUTHORIZED
    forbidden_resp = await ac.post(
        "/api/v1/documents/generate",
        json=_base_generate_payload(valid_token, period_id="Y1_SEM"),
    )
    assert forbidden_resp.status_code == 403
    assert forbidden_resp.json()["code"] == "PERIOD_NOT_AUTHORIZED"

    # 4. Publish new RuleSet v3.2.0 -> old token becomes stale (409 RULE_VERSION_CHANGED)
    await _publish_rule_set(ac, auth_headers, "v3.2.0")
    stale_resp = await ac.post(
        "/api/v1/documents/generate",
        json=_base_generate_payload(valid_token, period_id="Y2_SUM"),
    )
    assert stale_resp.status_code == 409
    assert stale_resp.json()["code"] == "RULE_VERSION_CHANGED"


@pytest.mark.asyncio
async def test_multi_template_key_coexistence_with_erciyes_forms(doc_api_env) -> None:
    ac, auth_headers, _, _, _ = doc_api_env
    rule_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")
    await _upload_and_activate_official_template(ac, auth_headers, version="3.1.0")

    # Build minimal synthetic control form template
    ctrl_doc = Document()
    ctrl_doc.add_paragraph("ERCIYES STAJ KONTROL FORMU - {{application_date}}")
    ctrl_doc.add_paragraph("{{student_name}} / {{student_no}}")
    ctrl_doc.add_paragraph(
        "{{has_previous_internship_no_box}} Onceki yok | "
        "{{has_previous_internship_yes_box}} Onceki var: {{prev_internship_1_company}} ({{prev_internship_1_days}})"
    )
    ctrl_doc.add_paragraph(
        "{{checklist_docs_box}} Basvuru | "
        "{{checklist_company_agreement_box}} Anlasma | "
        "{{checklist_engineer_box}} Muhendis | "
        "{{checklist_rejected_resubmission_box}} Red | "
        "{{checklist_same_company_approval_box}} Ayni yer"
    )
    ctrl_buf = io.BytesIO()
    ctrl_doc.save(ctrl_buf)

    up_ctrl = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={
            "template_key": "erciyes_control_form",
            "name": "Erciyes Staj Başvuru Kontrol Formu",
            "version": "1.0.0",
        },
        files={"file": ("kontrol.docx", ctrl_buf.getvalue(), "application/octet-stream")},
    )
    assert up_ctrl.status_code == 201
    act_ctrl = await ac.patch(
        f"/api/v1/admin/templates/{up_ctrl.json()['id']}/activate",
        headers=auth_headers,
    )
    assert act_ctrl.status_code == 200

    # Both template_key values must now be active simultaneously
    active_list = [
        item["template_key"]
        for item in (await ac.get("/api/v1/admin/templates", headers=auth_headers)).json()
        if item["is_active"]
    ]
    assert set(active_list) == {"internship_application_form", "erciyes_control_form"}

    token = issue_document_authorization_token(
        analysis_hash="ctrl123",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y2_SUM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )

    gen_ctrl = await ac.post(
        "/api/v1/documents/generate",
        json={
            "document_authorization_token": token,
            "period_id": "Y2_SUM",
            "template_key": "erciyes_control_form",
            "output_format": "docx",
            "student_name": "Deniz Arslan",
            "student_no": "1030510999",
            "application_date": "2026-06-20",
            "has_previous_internship": True,
            "prev_internship_1_company": "Ornek Yazilim A.S.",
            "prev_internship_1_days": 20,
            "checklist_docs_completed": True,
            "checklist_company_agreement": True,
            "checklist_engineer_present": True,
        },
    )
    assert gen_ctrl.status_code == 200
    assert "staj_kontrol_formu_Y2_SUM.docx" in gen_ctrl.headers["content-disposition"]
    rendered_text = "\n".join(p.text for p in Document(io.BytesIO(gen_ctrl.content)).paragraphs)
    assert "☑ Onceki var: Ornek Yazilim A.S. (20)" in rendered_text
    assert "☐ Onceki yok" in rendered_text


@pytest.mark.asyncio
async def test_native_pdf_overlay_upload_activate_and_generate_control_form(doc_api_env) -> None:
    ac, auth_headers, _, _, tmpfs_dir = doc_api_env
    rule_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")
    pdf_tpl = _make_synthetic_erciyes_control_pdf()

    # Uploading a PDF under the default template_key must still be rejected as 415
    rejected = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"name": "Yanlis Anahtar", "version": "1.0.0"},
        files={"file": ("kontrol.pdf", pdf_tpl, "application/pdf")},
    )
    assert rejected.status_code == 415
    assert rejected.json()["code"] == "INVALID_DOCX_TEMPLATE"

    # Uploading the official control PDF under erciyes_control_form succeeds
    up = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={
            "template_key": "erciyes_control_form",
            "name": "Erciyes Orijinal Kontrol Formu (PDF)",
            "version": "2.0.0",
        },
        files={"file": ("staj_basvuru_kontrol_formu.pdf", pdf_tpl, "application/pdf")},
    )
    assert up.status_code == 201
    tpl_id = up.json()["id"]

    act = await ac.patch(f"/api/v1/admin/templates/{tpl_id}/activate", headers=auth_headers)
    assert act.status_code == 200
    assert act.json()["is_active"] is True

    dl = await ac.get(f"/api/v1/admin/templates/{tpl_id}/download", headers=auth_headers)
    assert dl.status_code == 200
    assert dl.headers["content-type"] == "application/pdf"
    assert dl.content == pdf_tpl

    token = issue_document_authorization_token(
        analysis_hash="pdfctrl",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y2_SUM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )

    # Requesting DOCX for a native PDF template returns 422 TEMPLATE_FORMAT_UNSUPPORTED
    docx_err = await ac.post(
        "/api/v1/documents/generate",
        json={
            "document_authorization_token": token,
            "period_id": "Y2_SUM",
            "template_key": "erciyes_control_form",
            "output_format": "docx",
            "student_name": "Deniz Arslan",
            "student_no": "1030510999",
            "checklist_docs_completed": True,
            "checklist_company_agreement": True,
            "checklist_engineer_present": True,
        },
    )
    assert docx_err.status_code == 422
    assert docx_err.json()["code"] == "TEMPLATE_FORMAT_UNSUPPORTED"

    # Requesting PDF renders checkbox fills & fields strictly in RAM
    pdf_ok = await ac.post(
        "/api/v1/documents/generate",
        json={
            "document_authorization_token": token,
            "period_id": "Y2_SUM",
            "template_key": "erciyes_control_form",
            "output_format": "pdf",
            "student_name": "Deniz Arslan",
            "student_no": "1030510999",
            "application_date": "2027-06-15",
            "has_previous_internship": False,
            "checklist_docs_completed": True,
            "checklist_company_agreement": True,
            "checklist_engineer_present": True,
        },
    )
    assert pdf_ok.status_code == 200
    assert pdf_ok.headers["content-type"] == "application/pdf"
    assert pdf_ok.headers["cache-control"] == "no-store"
    assert "staj_kontrol_formu_Y2_SUM.pdf" in pdf_ok.headers["content-disposition"]
    assert not tmpfs_dir.exists() or list(tmpfs_dir.iterdir()) == []

    pdoc = pymupdf.open(stream=pdf_ok.content, filetype="pdf")
    try:
        out_text = pdoc[0].get_text("text")
        dark_boxes = [
            d
            for d in pdoc[0].get_drawings()
            if d.get("fill") is not None and all(abs(c - 0.12) < 0.02 for c in d["fill"])
        ]
    finally:
        pdoc.close()

    assert len(dark_boxes) == 4  # no_prev=True + 3 required checklist boxes
    assert "Deniz Arslan" in out_text
    assert "1030510999" in out_text
    assert "15.06.2027" in out_text

    # Public endpoint lists only active templates without admin auth
    pub_list = await ac.get("/api/v1/documents/templates")
    assert pub_list.status_code == 200
    pub_keys = {item["template_key"] for item in pub_list.json()}
    assert pub_keys == {"erciyes_control_form"}
    assert all(item["is_active"] for item in pub_list.json())


async def _upload_and_activate_default_docx(ac: AsyncClient, auth_headers: dict[str, str]) -> str:
    tpl_bytes = (REPO_ROOT / "assets" / "templates" / "staj_basvuru_formu_v3_1.docx").read_bytes() if (
        REPO_ROOT / "assets" / "templates" / "staj_basvuru_formu_v3_1.docx"
    ).exists() else (REPO_ROOT / "assets" / "templates" / "erciyes_zorunlu_staj_formu_template.docx").read_bytes()
    tpl_key = "internship_application_form"
    if not (REPO_ROOT / "assets" / "templates" / "staj_basvuru_formu_v3_1.docx").exists():
        # Create minimal valid docx with all default placeholders
        doc = Document()
        doc.add_paragraph(
            "{{student_name}} {{student_no}} {{department}} {{class_year}} {{phone}} {{email}} "
            "{{address}} {{period_id}} {{period_name}} {{start_date}} {{end_date}} {{work_days}} {{workday_mode}} "
            "{{company_name}} {{company_tax_no}} {{company_phone}} {{company_address}} "
            "{{supervisor_name}} {{application_date}} {{rule_version}}"
        )
        buf = io.BytesIO()
        doc.save(buf)
        tpl_bytes = buf.getvalue()

    up = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"template_key": tpl_key, "name": "Test App Form", "version": "1.0.t03"},
        files={
            "file": (
                "app.docx",
                tpl_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert up.status_code == 201, up.text
    tid = up.json()["id"]
    act = await ac.patch(f"/api/v1/admin/templates/{tid}/activate", headers=auth_headers)
    assert act.status_code == 200
    return tid


async def _seed_2027_summer_and_july15(ac: AsyncClient, auth_headers: dict[str, str]) -> None:
    p_sum = await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": "Y3_SUM",
            "academic_year": "2026-2027",
            "academic_year_index": 3,
            "period_type": "SUM",
            "start_date": "2027-06-14",
            "end_date": "2027-09-10",
            "internship_start_date": "2027-06-21",
            "internship_end_date": "2027-09-03",
        },
    )
    assert p_sum.status_code == 201
    p_sem = await ac.post(
        "/api/v1/admin/academic-periods",
        headers=auth_headers,
        json={
            "id": "Y3_SEM",
            "academic_year": "2026-2027",
            "academic_year_index": 3,
            "period_type": "SEM",
            "start_date": "2027-01-18",
            "end_date": "2027-02-19",
            "internship_start_date": "2027-01-18",
            "internship_end_date": "2027-02-19",
        },
    )
    assert p_sem.status_code == 201
    h = await ac.post(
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
    assert h.status_code == 201


@pytest.mark.asyncio
async def test_t03_work_days_mismatch_returns_422_with_expected_end_date(doc_api_env) -> None:
    ac, auth_headers, _, _, _ = doc_api_env
    rule_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")
    await _upload_and_activate_default_docx(ac, auth_headers)
    await _seed_2027_summer_and_july15(ac, auth_headers)

    token = issue_document_authorization_token(
        analysis_hash="t03a",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y3_SUM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )
    payload = _base_generate_payload(token, period_id="Y3_SUM")
    payload["start_date"] = "2027-06-28"
    payload["end_date"] = "2027-07-23"  # Missing 15 Temmuz -> actually 19 workdays!
    payload["work_days"] = 20
    payload["application_date"] = "2027-06-01"

    resp = await ac.post("/api/v1/documents/generate", json=payload)
    assert resp.status_code == 422
    body = resp.json()
    assert body["code"] == "WORK_DAYS_MISMATCH"
    assert body["details"]["expected_end_date"] == "2027-07-26"
    assert body["details"]["expected_end_date_tr"] == "26.07.2027"


@pytest.mark.asyncio
async def test_t03_valid_dates_return_200_and_render_tr_date_format(doc_api_env) -> None:
    ac, auth_headers, _, _, _ = doc_api_env
    rule_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")
    await _upload_and_activate_default_docx(ac, auth_headers)
    await _seed_2027_summer_and_july15(ac, auth_headers)

    token = issue_document_authorization_token(
        analysis_hash="t03b",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y3_SUM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )
    payload = _base_generate_payload(token, period_id="Y3_SUM")
    payload["start_date"] = "2027-06-28"
    payload["end_date"] = "2027-07-26"
    payload["work_days"] = 20
    payload["application_date"] = "2027-06-01"

    resp = await ac.post("/api/v1/documents/generate", json=payload)
    assert resp.status_code == 200
    text = "\n".join(p.text for p in Document(io.BytesIO(resp.content)).paragraphs)
    assert "28.06.2027" in text
    assert "26.07.2027" in text
    assert "01.06.2027" in text
    assert "2027-06-28" not in text


@pytest.mark.asyncio
async def test_t03_finding_5_six_date_scenarios(doc_api_env) -> None:
    ac, auth_headers, _, _, _ = doc_api_env
    rule_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")
    await _upload_and_activate_default_docx(ac, auth_headers)
    await _seed_2027_summer_and_july15(ac, auth_headers)

    token = issue_document_authorization_token(
        analysis_hash="t03c",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y3_SUM", "Y3_SEM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )

    # (a) Window outside Y3_SUM (starts 2027-06-07 < 2027-06-21)
    p_out = _base_generate_payload(token, period_id="Y3_SUM")
    p_out["start_date"] = "2027-06-07"
    p_out["end_date"] = "2027-07-02"
    p_out["work_days"] = 20
    p_out["application_date"] = "2027-05-01"
    r_out = await ac.post("/api/v1/documents/generate", json=p_out)
    assert r_out.status_code == 422
    assert r_out.json()["code"] == "DATE_OUTSIDE_PERIOD"

    # (a2) Authorized period that has no academic calendar row must never yield a document
    undefined_token = issue_document_authorization_token(
        analysis_hash="t03c-undefined",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y5_SEM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )
    p_undef = _base_generate_payload(undefined_token, period_id="Y5_SEM")
    p_undef["start_date"] = "2027-06-28"
    p_undef["end_date"] = "2027-07-26"
    p_undef["work_days"] = 20
    p_undef["application_date"] = "2027-06-01"
    r_undef = await ac.post("/api/v1/documents/generate", json=p_undef)
    assert r_undef.status_code == 422
    assert r_undef.json()["code"] == "PERIOD_NOT_DEFINED"

    # (b) Summer dates sent under Y3_SEM
    p_sem = _base_generate_payload(token, period_id="Y3_SEM")
    p_sem["start_date"] = "2027-06-28"
    p_sem["end_date"] = "2027-07-26"
    p_sem["work_days"] = 20
    p_sem["application_date"] = "2027-06-01"
    r_sem = await ac.post("/api/v1/documents/generate", json=p_sem)
    assert r_sem.status_code == 422
    assert r_sem.json()["code"] == "DATE_OUTSIDE_PERIOD"

    # (c) 120 workdays in 1 day
    p_120 = _base_generate_payload(token, period_id="Y3_SUM")
    p_120["start_date"] = "2027-06-28"
    p_120["end_date"] = "2027-06-28"
    p_120["work_days"] = 120
    p_120["application_date"] = "2027-06-01"
    r_120 = await ac.post("/api/v1/documents/generate", json=p_120)
    assert r_120.status_code == 422
    assert r_120.json()["code"] == "WORK_DAYS_MISMATCH"

    # (d) Weekend start (Saturday 2027-06-26)
    p_wknd = _base_generate_payload(token, period_id="Y3_SUM")
    p_wknd["start_date"] = "2027-06-26"
    p_wknd["end_date"] = "2027-07-26"
    p_wknd["work_days"] = 20
    p_wknd["application_date"] = "2027-06-01"
    r_wknd = await ac.post("/api/v1/documents/generate", json=p_wknd)
    assert r_wknd.status_code == 422
    assert r_wknd.json()["code"] == "START_DATE_NOT_WORKDAY"

    # (e) Application 1 day before start (D-1 temporary decision: warn, do NOT block)
    p_soon = _base_generate_payload(token, period_id="Y3_SUM")
    p_soon["start_date"] = "2027-06-28"
    p_soon["end_date"] = "2027-07-26"
    p_soon["work_days"] = 20
    p_soon["application_date"] = "2027-06-27"
    r_soon = await ac.post("/api/v1/documents/generate", json=p_soon)
    assert r_soon.status_code == 200

    # (f) Saturday disabled in rules, 6-day mode requested
    p_sat = _base_generate_payload(token, period_id="Y3_SUM")
    p_sat["start_date"] = "2027-06-28"
    p_sat["end_date"] = "2027-07-26"
    p_sat["work_days"] = 20
    p_sat["workday_mode"] = "6_DAYS"
    p_sat["weekly_work_days"] = 6
    p_sat["application_date"] = "2027-06-01"
    r_sat = await ac.post("/api/v1/documents/generate", json=p_sat)
    assert r_sat.status_code == 422
    assert r_sat.json()["code"] == "SATURDAY_NOT_ALLOWED"


@pytest.mark.asyncio
async def test_t03_dates_required_returns_422_code(doc_api_env) -> None:
    ac, auth_headers, _, _, _ = doc_api_env
    rule_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")
    await _upload_and_activate_default_docx(ac, auth_headers)

    token = issue_document_authorization_token(
        analysis_hash="t03d",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y2_SUM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )
    payload = _base_generate_payload(token, period_id="Y2_SUM")
    payload.pop("start_date")
    payload.pop("end_date")
    payload.pop("work_days")

    resp = await ac.post("/api/v1/documents/generate", json=payload)
    assert resp.status_code == 422
    assert resp.json()["code"] == "DATES_REQUIRED"


@pytest.mark.asyncio
async def test_t03_control_form_requires_checklist_fields_and_respects_false(doc_api_env) -> None:
    ac, auth_headers, _, _, _ = doc_api_env
    rule_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")
    pdf_tpl = _make_synthetic_erciyes_control_pdf()
    up = await ac.post(
        "/api/v1/admin/templates",
        headers=auth_headers,
        data={"template_key": "erciyes_control_form", "name": "Kontrol PDF", "version": "1.0.t03"},
        files={"file": ("ctrl.pdf", pdf_tpl, "application/pdf")},
    )
    assert up.status_code == 201
    act = await ac.patch(f"/api/v1/admin/templates/{up.json()['id']}/activate", headers=auth_headers)
    assert act.status_code == 200

    token = issue_document_authorization_token(
        analysis_hash="t03e",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y2_SUM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )

    # Omitting the 3 checklist fields must fail with 422
    r_missing = await ac.post(
        "/api/v1/documents/generate",
        json={
            "document_authorization_token": token,
            "period_id": "Y2_SUM",
            "template_key": "erciyes_control_form",
            "output_format": "pdf",
            "student_name": "Deniz Arslan",
            "student_no": "1030510999",
        },
    )
    assert r_missing.status_code == 422

    # Explicitly sending False must leave those checkboxes unfilled in rendered PDF
    r_false = await ac.post(
        "/api/v1/documents/generate",
        json={
            "document_authorization_token": token,
            "period_id": "Y2_SUM",
            "template_key": "erciyes_control_form",
            "output_format": "pdf",
            "student_name": "Deniz Arslan",
            "student_no": "1030510999",
            "has_previous_internship": False,
            "checklist_docs_completed": False,
            "checklist_company_agreement": False,
            "checklist_engineer_present": False,
        },
    )
    assert r_false.status_code == 200
    pdoc = pymupdf.open(stream=r_false.content, filetype="pdf")
    try:
        dark_boxes = [
            d
            for d in pdoc[0].get_drawings()
            if d.get("fill") is not None and all(abs(c - 0.12) < 0.02 for c in d["fill"])
        ]
    finally:
        pdoc.close()
    assert len(dark_boxes) == 1  # ONLY no_prev=True box should be filled!


@pytest.mark.asyncio
async def test_t08_libreoffice_semaphore_caps_concurrency_and_keeps_health_fast(
    doc_api_env,
    monkeypatch,
) -> None:
    import threading
    import time

    from app.modules.doc_generator import service as doc_service

    ac, auth_headers, _, _, tmpfs_dir = doc_api_env
    rule_id = await _publish_rule_set(ac, auth_headers, "v3.1.0")
    await _upload_and_activate_default_docx(ac, auth_headers)

    lock = threading.Lock()
    active = 0
    max_active = 0

    def _fake_convert(docx_bytes: bytes, *, tmpfs_dir: str, timeout_seconds: int = 30) -> bytes:
        nonlocal active, max_active
        with lock:
            active += 1
            if active > max_active:
                max_active = active
        try:
            time.sleep(0.15)
            return b"%PDF-1.4\n%fake\n"
        finally:
            with lock:
                active -= 1

    monkeypatch.setattr(doc_service, "convert_docx_bytes_to_pdf_tmpfs", _fake_convert)

    token = issue_document_authorization_token(
        analysis_hash="t08a",
        rule_set_id=rule_id,
        rule_version="v3.1.0",
        eligible_period_ids=["Y2_SUM"],
        keys=TEST_HMAC_KEYS,
        active_kid="v1",
    )
    payload = _base_generate_payload(token, period_id="Y2_SUM")
    payload["output_format"] = "pdf"

    async def _health_probe() -> tuple[int, float]:
        await asyncio.sleep(0.05)
        t0 = time.perf_counter()
        resp = await ac.get("/health")
        return resp.status_code, time.perf_counter() - t0

    tasks = [ac.post("/api/v1/documents/generate", json=payload) for _ in range(10)]
    health_task = asyncio.create_task(_health_probe())
    responses = await asyncio.gather(*tasks)
    health_status, health_elapsed = await health_task

    assert all(r.status_code == 200 for r in responses)
    assert max_active <= 2, f"Expected max 2 concurrent LibreOffice calls, saw {max_active}"
    assert health_status == 200
    assert health_elapsed < 0.5, f"/health took too long: {health_elapsed:.3f}s"
    assert not tmpfs_dir.exists() or list(tmpfs_dir.iterdir()) == []


@pytest.mark.asyncio
async def test_t08_libreoffice_queue_timeout_returns_503_with_retry_after(
    tmp_path: Path,
    monkeypatch,
) -> None:
    import threading
    import time

    from app.modules.doc_generator import service as doc_service

    db_file = tmp_path / "t08_busy.db"
    templates_dir = tmp_path / "t08_tpl"
    tmpfs_dir = tmp_path / "t08_tmpfs"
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
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        rate_limit_enabled=False,
        admin_jwt_secret="t08-busy-test-jwt-secret-min-32-bytes",
        hmac_active_kid="v1",
        hmac_keys_json=json.dumps(TEST_HMAC_KEYS),
        templates_storage_dir=str(templates_dir),
        tmpfs_dir=str(tmpfs_dir),
        libreoffice_max_concurrency=1,
        libreoffice_queue_timeout_seconds=0.05,
    )
    app = create_app(settings, rate_limiter=InMemoryRateLimiter(max_requests=200))

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_rag_db] = _override_get_db

    started = threading.Event()

    def _slow_convert(docx_bytes: bytes, *, tmpfs_dir: str, timeout_seconds: int = 30) -> bytes:
        started.set()
        time.sleep(0.3)
        return b"%PDF-1.4\n%slow\n"

    monkeypatch.setattr(doc_service, "convert_docx_bytes_to_pdf_tmpfs", _slow_convert)

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as ac:
            login = await ac.post(
                "/api/v1/admin/auth/login",
                json={"email": "komisyon.admin@univ.edu.tr", "password": "StrongPassword123!"},
            )
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            rule_id = await _publish_rule_set(ac, headers, "v3.1.0")
            await _upload_and_activate_default_docx(ac, headers)

            token = issue_document_authorization_token(
                analysis_hash="t08b",
                rule_set_id=rule_id,
                rule_version="v3.1.0",
                eligible_period_ids=["Y2_SUM"],
                keys=TEST_HMAC_KEYS,
                active_kid="v1",
            )
            payload = _base_generate_payload(token, period_id="Y2_SUM")
            payload["output_format"] = "pdf"

            t1 = asyncio.create_task(ac.post("/api/v1/documents/generate", json=payload))
            await asyncio.to_thread(started.wait, 2.0)
            r2 = await ac.post("/api/v1/documents/generate", json=payload)
            r1 = await t1

            assert r1.status_code == 200
            assert r2.status_code == 503
            assert r2.json()["code"] == "SERVICE_BUSY"
            assert "Retry-After" in r2.headers
    finally:
        await engine.dispose()
