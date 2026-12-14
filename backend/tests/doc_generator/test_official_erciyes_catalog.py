from __future__ import annotations

import io
import json
import sys
from collections.abc import AsyncGenerator
from pathlib import Path

import pymupdf
import pytest
import pytest_asyncio
from docx import Document
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.core.db_models import Base, RagBase  # noqa: E402
from app.core.database import get_db  # noqa: E402
from app.core.hmac_tokens import issue_document_authorization_token  # noqa: E402
from app.core.rate_limit import InMemoryRateLimiter  # noqa: E402
from app.main import create_app  # noqa: E402
from app.modules.doc_generator.renderer import (  # noqa: E402
    ERCIYES_CONTROL_FORM_KEY,
    compute_sha256_prefixed,
    describe_template_metadata,
    extract_docx_placeholders,
    render_erciyes_control_pdf_bytes,
    validate_erciyes_control_pdf_template,
    validate_static_pdf_template,
    validate_template_placeholders,
)
from app.modules.rag_assistant.deps import get_rag_db  # noqa: E402
from app.modules.rules_engine.service import RulesEngineService  # noqa: E402
from scripts.seed_dev_data import seed_dev_data  # noqa: E402

TEST_HMAC_KEYS = {"v1": "official-catalog-test-hmac-32-bytes!"}


def _manifest_entries() -> list[dict]:
    manifest_path = REPO_ROOT / "assets" / "templates" / "erciyes_templates_manifest.json"
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def test_official_manifest_files_exist_and_validate() -> None:
    entries = _manifest_entries()
    assert len(entries) == 15

    for entry in entries:
        file_path = REPO_ROOT / entry["file_path"]
        assert file_path.is_file(), f"Missing official file: {entry['file_path']}"
        raw = file_path.read_bytes()
        assert compute_sha256_prefixed(raw) == entry["checksum"]

        meta = describe_template_metadata(entry["template_key"], file_path.name)
        assert meta["file_format"] == entry["file_format"]
        assert meta["is_fillable"] == entry["is_fillable"]
        assert meta["supports_pdf_overlay"] == entry["supports_pdf_overlay"]
        assert meta["category"] == entry["category"]

        if entry["template_key"] == ERCIYES_CONTROL_FORM_KEY:
            placeholders = validate_erciyes_control_pdf_template(raw)
            assert len(placeholders) == 14
        elif entry["file_format"] == "pdf":
            assert validate_static_pdf_template(raw) == []
        else:
            found = extract_docx_placeholders(raw)
            validate_template_placeholders(found, template_key=entry["template_key"])


def test_real_erciyes_control_form_pdf_overlay_renders_in_ram() -> None:
    pdf_path = REPO_ROOT / "assets" / "templates" / "staj_basvuru_kontrol_formu.pdf"
    raw_pdf = pdf_path.read_bytes()
    rendered = render_erciyes_control_pdf_bytes(
        raw_pdf,
        {
            "student_name": "Mehmet Emin Demir",
            "student_no": "1030510999",
            "application_date": "2026-06-22",
            "prev_internship_1_company": "Erciyes Teknopark A.Ş.",
            "prev_internship_1_days": "20",
            "prev_internship_2_company": "",
            "prev_internship_2_days": "",
        },
        flags={
            "has_previous_internship": True,
            "checklist_docs_completed": True,
            "checklist_company_agreement": True,
            "checklist_engineer_present": True,
            "checklist_rejected_resubmission": False,
            "checklist_same_company_approval": False,
        },
    )
    assert rendered.lstrip().startswith(b"%PDF-")
    doc = pymupdf.open(stream=rendered, filetype="pdf")
    try:
        assert len(doc) == 1
        extracted = doc[0].get_text()
        assert "1030510999" in extracted
        assert "Mehmet Emin Demir" in extracted
        assert "22.06.2026" in extracted
    finally:
        doc.close()


@pytest_asyncio.fixture
async def catalog_api_env(tmp_path: Path):
    db_file = tmp_path / "catalog_test.db"
    templates_dir = tmp_path / "templates_storage"
    tmpfs_dir = tmp_path / "tmpfs_docs"

    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(RagBase.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        rate_limit_enabled=False,
        admin_jwt_secret="catalog-test-jwt-secret-min-32-bytes",
        hmac_active_kid="v1",
        hmac_keys_json=json.dumps(TEST_HMAC_KEYS),
        templates_storage_dir=str(templates_dir),
        tmpfs_dir=str(tmpfs_dir),
        max_upload_bytes=5_242_880,
        cors_origins=["http://localhost:5173"],
    )

    async with session_factory() as session:
        await seed_dev_data(
            session,
            settings,
            repo_root=REPO_ROOT,
            admin_email="komisyon.admin@univ.edu.tr",
            admin_password="StrongPassword123!",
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
        token = login_resp.json()["access_token"]
        yield ac, session_factory, {"Authorization": f"Bearer {token}"}

    await engine.dispose()


@pytest.mark.asyncio
async def test_public_template_catalog_download_and_overlay_flow(catalog_api_env) -> None:
    ac, session_factory, headers = catalog_api_env

    # 1. Public list returns all 15 seeded active Erciyes documents with rich metadata
    list_resp = await ac.get("/api/v1/documents/templates")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 15

    by_key = {item["template_key"]: item for item in items}
    assert by_key["erciyes_control_form"]["file_format"] == "pdf"
    assert by_key["erciyes_control_form"]["supports_pdf_overlay"] is True
    assert by_key["erciyes_control_form"]["is_fillable"] is True
    assert by_key["erciyes_mandatory_internship_form"]["file_format"] == "docx"
    assert by_key["erciyes_mandatory_internship_form"]["is_fillable"] is True
    assert by_key["erciyes_report_writing_guide"]["file_format"] == "pdf"
    assert by_key["erciyes_report_writing_guide"]["is_fillable"] is False
    assert by_key["erciyes_report_sample_tr"]["category"] == "report_tr"
    assert by_key["erciyes_report_sample_en"]["category"] == "report_en"

    # 2. Anonymous user can download active official PDF and DOCX templates
    guide_id = by_key["erciyes_report_writing_guide"]["id"]
    guide_dl = await ac.get(f"/api/v1/documents/templates/{guide_id}/download")
    assert guide_dl.status_code == 200
    assert guide_dl.headers["content-type"].startswith("application/pdf")
    assert guide_dl.content == (REPO_ROOT / "assets/templates/erciyes/staj_raporu_yazim_kilavuzu.pdf").read_bytes()

    report_id = by_key["erciyes_report_sample_tr"]["id"]
    report_dl = await ac.get(f"/api/v1/documents/templates/{report_id}/download")
    assert report_dl.status_code == 200
    doc = Document(io.BytesIO(report_dl.content))
    assert len(doc.paragraphs) > 0

    # 3. Admin can upload & activate new version of a static PDF; inactive old version returns 404 publicly
    abroad_pdf = (REPO_ROOT / "assets/templates/erciyes/staj_yurtdisi_dilekce.pdf").read_bytes()
    upload_resp = await ac.post(
        "/api/v1/admin/templates",
        headers=headers,
        data={
            "template_key": "erciyes_abroad_petition",
            "name": "Yurtdışı Staj Dilekçesi (Güncel)",
            "version": "1.1.0",
        },
        files={"file": ("staj_yurtdisi_dilekce.pdf", abroad_pdf, "application/pdf")},
    )
    assert upload_resp.status_code == 201
    new_abroad_id = upload_resp.json()["id"]
    old_abroad_id = by_key["erciyes_abroad_petition"]["id"]

    # Inactive template must not be downloadable anonymously
    inactive_dl = await ac.get(f"/api/v1/documents/templates/{new_abroad_id}/download")
    assert inactive_dl.status_code == 404

    act_resp = await ac.patch(f"/api/v1/admin/templates/{new_abroad_id}/activate", headers=headers)
    assert act_resp.status_code == 200
    assert (await ac.get(f"/api/v1/documents/templates/{old_abroad_id}/download")).status_code == 404
    assert (await ac.get(f"/api/v1/documents/templates/{new_abroad_id}/download")).status_code == 200

    # Corrupt PDF upload must be rejected with 415
    bad_pdf_resp = await ac.post(
        "/api/v1/admin/templates",
        headers=headers,
        data={
            "template_key": "erciyes_abroad_petition",
            "name": "Bozuk PDF",
            "version": "1.2.0",
        },
        files={"file": ("bozuk.pdf", b"%PDF-1.4\ncorrupt", "application/pdf")},
    )
    assert bad_pdf_resp.status_code == 415

    # 4. Generate control form PDF via real overlay & reject generate on static petition template
    async with session_factory() as session:
        rs = await RulesEngineService(session).get_published_or_404()
        auth_token = issue_document_authorization_token(
            analysis_hash="sha256:test-analysis-hash",
            rule_set_id=rs.id,
            rule_version=rs.version_tag,
            eligible_period_ids=["Y2_SUM"],
            keys=TEST_HMAC_KEYS,
            active_kid="v1",
        )

    control_gen = await ac.post(
        "/api/v1/documents/generate",
        json={
            "document_authorization_token": auth_token,
            "period_id": "Y2_SUM",
            "template_key": "erciyes_control_form",
            "output_format": "pdf",
            "student_name": "Ayşe Yılmaz",
            "student_no": "1030510111",
            "application_date": "2026-06-20",
            "has_previous_internship": False,
            "checklist_docs_completed": True,
            "checklist_company_agreement": True,
            "checklist_engineer_present": True,
        },
    )
    assert control_gen.status_code == 200
    assert control_gen.headers["content-type"].startswith("application/pdf")

    static_gen = await ac.post(
        "/api/v1/documents/generate",
        json={
            "document_authorization_token": auth_token,
            "period_id": "Y2_SUM",
            "template_key": "erciyes_abroad_petition",
            "output_format": "pdf",
            "student_name": "Ayşe Yılmaz",
            "student_no": "1030510111",
        },
    )
    assert static_gen.status_code == 422
    assert static_gen.json()["code"] == "TEMPLATE_NOT_FILLABLE"
