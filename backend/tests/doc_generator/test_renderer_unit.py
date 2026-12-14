from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pymupdf
import pytest
from docx import Document
from docx.oxml import parse_xml

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.errors import ApiError  # noqa: E402
from app.modules.doc_generator.renderer import (  # noqa: E402
    DEFAULT_TEMPLATE_KEY,
    ERCIYES_CONTROL_FORM_KEY,
    ERCIYES_MANDATORY_FORM_KEY,
    ERCIYES_MANDATORY_REQUIRED_PLACEHOLDERS,
    OPTIONAL_PLACEHOLDERS,
    REQUIRED_PLACEHOLDERS,
    compute_sha256_prefixed,
    convert_docx_bytes_to_pdf_tmpfs,
    extract_docx_placeholders,
    render_docx_bytes,
    render_erciyes_control_pdf_bytes,
    validate_erciyes_control_pdf_template,
    validate_template_placeholders,
)

OFFICIAL_DOCX_PATH = REPO_ROOT / "assets" / "templates" / "erciyes_zorunlu_staj_formu_template.docx"
SCHEMA_PATH = REPO_ROOT / "assets" / "templates" / "template_placeholders_schema.json"


def _make_docx_bytes(paragraphs: list[str]) -> bytes:
    doc = Document()
    for text in paragraphs:
        doc.add_paragraph(text)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_default_template_docx_bytes() -> bytes:
    doc = Document()
    doc.sections[0].header.paragraphs[0].text = "Sürüm: {{rule_version}}"
    doc.sections[0].footer.paragraphs[0].text = "Başvuru Tarihi: {{application_date}}"
    doc.add_paragraph("Öğrenci: {{student_name}}")
    doc.add_paragraph("Notlar: {{notes}}")

    table_fields = sorted(
        (REQUIRED_PLACEHOLDERS | OPTIONAL_PLACEHOLDERS)
        - {"rule_version", "application_date", "student_name", "notes"}
    )
    table = doc.add_table(rows=len(table_fields), cols=2)
    for row_idx, key in enumerate(table_fields):
        table.cell(row_idx, 0).text = key
        table.cell(row_idx, 1).text = f"{{{{{key}}}}}"

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _sample_values() -> dict[str, str]:
    return {
        "student_name": "Zeynep Şahin Çağlar",
        "student_no": "2201040042",
        "department": "Bilgisayar Mühendisliği",
        "class_year": "3",
        "phone": "+90 532 111 22 33",
        "email": "zeynep.caglar@ogrenci.univ.edu.tr",
        "address": "Üniversite Mah. Mühendislik Cad. No:14 Çankaya/Ankara",
        "period_id": "Y2_SUM",
        "period_name": "2. Sınıf Yaz Stajı",
        "start_date": "2026-07-06",
        "end_date": "2026-07-31",
        "work_days": "20",
        "workday_mode": "5_DAYS",
        "company_name": "Anadolu Yazılım ve Mühendislik A.Ş.",
        "company_tax_no": "1234567890",
        "company_phone": "+90 312 444 55 66",
        "company_email": "ik@anadoluyazilim.example",
        "company_address": "Teknokent A Blok No:5 Gölbaşı/Ankara",
        "supervisor_name": "Dr. Ahmet Yılmaz",
        "application_date": "2026-06-15",
        "rule_version": "v3.1.0",
        "tc_kimlik_masked": "12*******89",
        "notes": "5 iş günü (Cumartesi hariç) çalışma takvimi onaylanmıştır.",
    }


def test_official_template_schema_extraction_and_sha256() -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    template_bytes = OFFICIAL_DOCX_PATH.read_bytes()

    found = extract_docx_placeholders(template_bytes)
    validate_template_placeholders(found, template_key=ERCIYES_MANDATORY_FORM_KEY)

    expected_required = set(schema["required_placeholders"])
    expected_optional = set(schema["optional_placeholders"])
    assert expected_required == ERCIYES_MANDATORY_REQUIRED_PLACEHOLDERS
    assert expected_required.issubset(set(found))
    assert set(found).issubset(expected_required | expected_optional)

    digest = compute_sha256_prefixed(template_bytes)
    assert digest.startswith("sha256:")
    assert len(digest) == len("sha256:") + 64


def test_placeholder_validation_rejects_missing_unknown_and_corrupt_files() -> None:
    incomplete_docx = _make_docx_bytes(["Öğrenci: {{student_name}} ({{student_no}})"])
    found_incomplete = extract_docx_placeholders(incomplete_docx)
    with pytest.raises(ApiError) as missing_exc:
        validate_template_placeholders(found_incomplete, template_key=DEFAULT_TEMPLATE_KEY)
    assert missing_exc.value.status_code == 422
    assert missing_exc.value.code == "TEMPLATE_PLACEHOLDERS_INVALID"
    assert "company_name" in missing_exc.value.details["missing"]

    unknown_docx = _make_docx_bytes(["{{student_name}} {{unknown_evil_field}}"])
    found_unknown = extract_docx_placeholders(unknown_docx)
    with pytest.raises(ApiError) as unknown_exc:
        validate_template_placeholders(found_unknown, template_key=DEFAULT_TEMPLATE_KEY)
    assert unknown_exc.value.status_code == 422
    assert unknown_exc.value.code == "TEMPLATE_PLACEHOLDERS_INVALID"
    assert unknown_exc.value.details["unknown"] == ["unknown_evil_field"]

    for bad_bytes in (b"", b"not-a-docx-zip-file"):
        with pytest.raises(ApiError) as bad_exc:
            extract_docx_placeholders(bad_bytes)
        assert bad_exc.value.status_code == 415
        assert bad_exc.value.code == "INVALID_DOCX_TEMPLATE"


def test_split_run_placeholder_rendering_preserves_clean_text() -> None:
    doc = Document()
    paragraph = doc.add_paragraph()
    paragraph.add_run("Öğrenci Adı: ")
    paragraph.add_run("{{")
    paragraph.add_run("student_")
    paragraph.add_run("name")
    paragraph.add_run("}} - Kural: {{rule_version}}")

    buf = io.BytesIO()
    doc.save(buf)

    rendered = render_docx_bytes(
        buf.getvalue(),
        {"student_name": "Elif Kaya", "rule_version": "v3.1.0"},
    )
    rendered_doc = Document(io.BytesIO(rendered))
    assert rendered_doc.paragraphs[0].text == "Öğrenci Adı: Elif Kaya - Kural: v3.1.0"
    assert extract_docx_placeholders(rendered) == []


def test_official_template_renders_all_sections_and_converts_to_pdf_zero_retention(
    tmp_path: Path,
) -> None:
    template_bytes = _make_default_template_docx_bytes()
    values = _sample_values()

    rendered_docx = render_docx_bytes(template_bytes, values)
    assert extract_docx_placeholders(rendered_docx) == []

    rendered_doc = Document(io.BytesIO(rendered_docx))
    header_text = "\n".join(p.text for p in rendered_doc.sections[0].header.paragraphs)
    footer_text = "\n".join(p.text for p in rendered_doc.sections[0].footer.paragraphs)
    body_text = "\n".join(p.text for p in rendered_doc.paragraphs)
    table_text = "\n".join(
        cell.text for table in rendered_doc.tables for row in table.rows for cell in row.cells
    )

    assert "v3.1.0" in header_text
    assert "2026-06-15" in footer_text
    assert "Zeynep Şahin Çağlar" in body_text or "Zeynep Şahin Çağlar" in table_text
    assert "Anadolu Yazılım ve Mühendislik A.Ş." in table_text
    assert "Dr. Ahmet Yılmaz" in table_text

    tmpfs_dir = tmp_path / "tmpfs_docs"
    pdf_bytes = convert_docx_bytes_to_pdf_tmpfs(
        rendered_docx,
        tmpfs_dir=str(tmpfs_dir),
    )
    assert pdf_bytes.startswith(b"%PDF-")

    # Zero-Retention proof: tmpfs_dir must have zero leftover files/subdirectories.
    assert list(tmpfs_dir.iterdir()) == []

    pdf_doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        full_pdf_text = "\n".join(page.get_text("text") for page in pdf_doc)
    finally:
        pdf_doc.close()

    assert "2201040042" in full_pdf_text
    assert "v3.1.0" in full_pdf_text
    assert "1234567890" in full_pdf_text


def _make_erciyes_mandatory_with_textbox_docx() -> bytes:
    doc = Document()
    txbx_run = parse_xml(
        '<w:r xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:v="urn:schemas-microsoft-com:vml">'
        "<w:pict>"
        '<v:shape id="sgk_box" style="width:450pt;height:45pt">'
        "<v:textbox>"
        "<w:txbxContent>"
        "<w:p><w:r><w:t>5510 sayili kanun geregi {{work_days}} is gunu staj talebi.</w:t></w:r></w:p>"
        "</w:txbxContent>"
        "</v:textbox>"
        "</v:shape>"
        "</w:pict>"
        "</w:r>"
    )
    p = doc.add_paragraph()
    p._p.append(txbx_run)

    tbl = doc.add_table(rows=6, cols=4)
    tbl.cell(0, 0).text = "Ad Soyad"
    tbl.cell(0, 1).text = "{{student_name}}"
    tbl.cell(0, 2).text = "Ogrenci No"
    tbl.cell(0, 3).text = "{{student_no}}"
    tbl.cell(1, 0).text = "Ogretim Yili"
    tbl.cell(1, 1).text = "{{academic_year}}"
    tbl.cell(1, 2).text = "E-Posta / Tel"
    tbl.cell(1, 3).text = "{{email}} / {{phone}} / {{address}}"
    tbl.cell(2, 0).text = "Kurum"
    tbl.cell(2, 1).text = "{{company_name}} - {{company_activity_area}}"
    tbl.cell(2, 2).text = "Kurum Iletisim"
    tbl.cell(2, 3).text = "{{company_address}} / {{company_phone}} / {{company_email}}"
    tbl.cell(3, 0).text = "Tarihler"
    tbl.cell(3, 1).text = "{{start_date}} - {{end_date}}"
    tbl.cell(3, 2).text = "Haftalik Gun"
    tbl.cell(3, 3).text = "{{weekly_work_days}}"
    tbl.cell(4, 0).text = "Yetkili"
    tbl.cell(4, 1).text = "{{supervisor_name}} ({{supervisor_title}})"
    tbl.cell(4, 2).text = "Yetkili Iletisim"
    tbl.cell(4, 3).text = "{{supervisor_email}} / {{supervisor_phone}}"

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_textbox_placeholders_extracted_and_rendered_for_erciyes_forms(tmp_path: Path) -> None:
    tpl_bytes = _make_erciyes_mandatory_with_textbox_docx()
    found = extract_docx_placeholders(tpl_bytes)
    assert "work_days" in found
    validate_template_placeholders(found, template_key=ERCIYES_MANDATORY_FORM_KEY)

    values = {
        **_sample_values(),
        "academic_year": "2026-2027",
        "company_activity_area": "Kurumsal Yazılım Geliştirme",
        "weekly_work_days": "5",
        "supervisor_title": "Kıdemli Yazılım Mühendisi",
        "supervisor_email": "yetkili@firma.example",
        "supervisor_phone": "+90 352 111 22 33",
    }
    rendered = render_docx_bytes(tpl_bytes, values)
    assert extract_docx_placeholders(rendered) == []

    tmpfs_dir = tmp_path / "tmpfs_tbx"
    pdf_bytes = convert_docx_bytes_to_pdf_tmpfs(rendered, tmpfs_dir=str(tmpfs_dir))
    assert pdf_bytes.startswith(b"%PDF-")
    assert list(tmpfs_dir.iterdir()) == []

    pdf_doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        pdf_text = "\n".join(page.get_text("text") for page in pdf_doc)
    finally:
        pdf_doc.close()

    assert "20 is gunu staj talebi." in pdf_text
    assert "2026-2027" in pdf_text

    # Verify erciyes_control_form schema validation
    ctrl_docx = _make_docx_bytes(
        [
            "{{student_name}} ({{student_no}}) - {{application_date}}",
            "{{has_previous_internship_no_box}} Hayır | {{has_previous_internship_yes_box}} Evet",
            "{{checklist_docs_box}} Belgeler {{checklist_company_agreement_box}} Anlaşma {{checklist_engineer_box}} Mühendis",
        ]
    )
    ctrl_found = extract_docx_placeholders(ctrl_docx)
    validate_template_placeholders(ctrl_found, template_key=ERCIYES_CONTROL_FORM_KEY)


def _make_synthetic_erciyes_control_pdf() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page(width=595.3, height=841.9)
    page.insert_text((180, 100), "STAJ BASVURU KONTROL FORMU", fontsize=14, fontname="helv")
    for y in (196.3, 240.3, 408.7, 449.4, 487.7, 525.5, 558.7):
        x = 71.2 if y < 300 else 76.2
        page.draw_rect(
            pymupdf.Rect(x, y, x + 18.4, y + 17.0),
            color=(0, 0, 0),
            fill=(1, 1, 1),
            width=0.8,
            radius=0.18,
        )
    page.insert_text((76, 289), "Staj yeri: ........................................", fontsize=12)
    page.insert_text((76, 317), "Kabul gun sayisi: ...............................", fontsize=12)
    page.insert_text((317, 289), "Staj yeri: ........................................", fontsize=12)
    page.insert_text((317, 317), "Kabul gun sayisi: ...............................", fontsize=12)
    page.insert_text((331, 662), "Tarih:", fontsize=12)
    page.insert_text((331, 682), "Imza:", fontsize=12)
    page.insert_text((331, 702), "Ogrenci no:", fontsize=12)
    page.insert_text((331, 722), "Isim Soyisim:", fontsize=12)
    data = doc.tobytes()
    doc.close()
    return data


def test_erciyes_control_pdf_overlay_validates_and_fills_boxes_in_ram() -> None:
    tpl_pdf = _make_synthetic_erciyes_control_pdf()
    placeholders = validate_erciyes_control_pdf_template(tpl_pdf)
    assert "student_name" in placeholders
    assert "checklist_docs_box" in placeholders

    with pytest.raises(ApiError) as bad_pdf_exc:
        validate_erciyes_control_pdf_template(b"not-a-pdf")
    assert bad_pdf_exc.value.status_code == 415
    assert bad_pdf_exc.value.code == "INVALID_PDF_TEMPLATE"

    empty_doc = pymupdf.open()
    empty_doc.new_page()
    wrong_pdf = empty_doc.tobytes()
    empty_doc.close()
    with pytest.raises(ApiError) as wrong_exc:
        validate_erciyes_control_pdf_template(wrong_pdf)
    assert wrong_exc.value.status_code == 422
    assert wrong_exc.value.code == "TEMPLATE_PLACEHOLDERS_INVALID"

    rendered = render_erciyes_control_pdf_bytes(
        tpl_pdf,
        {
            "student_name": "Çağla Şimşek",
            "student_no": "1030510888",
            "application_date": "2027-06-15",
            "prev_internship_1_company": "Bilişim A.Ş.",
            "prev_internship_1_days": "20",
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
    assert rendered.startswith(b"%PDF-")

    out_doc = pymupdf.open(stream=rendered, filetype="pdf")
    try:
        out_page = out_doc[0]
        text = out_page.get_text("text")
        dark_fills = [
            d
            for d in out_page.get_drawings()
            if d.get("fill") is not None and all(abs(c - 0.12) < 0.02 for c in d["fill"])
        ]
    finally:
        out_doc.close()

    assert len(dark_fills) == 4  # has_previous=True (1) + first 3 checklist boxes (3)
    assert "15.06.2027" in text
    assert "1030510888" in text
    assert "Çağla Şimşek" in text
    assert "Bilişim A.Ş." in text
