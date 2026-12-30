from __future__ import annotations

import hashlib
import html as html_lib
import io
import os
import re
import shutil
import subprocess
import uuid
from collections.abc import Iterator
from datetime import date as DateType
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

import pymupdf
from docx import Document
from docx.document import Document as DocxDocument
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml.ns import qn
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph

from app.core.errors import ApiError

DEFAULT_TEMPLATE_KEY = "internship_application_form"
ERCIYES_MANDATORY_FORM_KEY = "erciyes_mandatory_internship_form"
ERCIYES_CONTROL_FORM_KEY = "erciyes_control_form"

STATIC_TEMPLATE_CATEGORIES: dict[str, str] = {
    "erciyes_abroad_petition": "petition",
    "erciyes_exemption_petition": "petition",
    "erciyes_report_writing_guide": "guide",
    "erciyes_report_sample_tr": "report_tr",
    "erciyes_cover_tr": "report_tr",
    "erciyes_first_page_tr": "report_tr",
    "erciyes_second_page_tr": "report_tr",
    "erciyes_third_page_tr": "report_tr",
    "erciyes_report_sample_en": "report_en",
    "erciyes_cover_en": "report_en",
    "erciyes_first_page_en": "report_en",
    "erciyes_second_page_en": "report_en",
    "erciyes_third_page_en": "report_en",
}

STATIC_REFERENCE_TEMPLATE_KEYS: frozenset[str] = frozenset(STATIC_TEMPLATE_CATEGORIES.keys())


def describe_template_metadata(template_key: str, file_path: str) -> dict[str, object]:
    """Return client-facing format, fillability, PDF overlay, and category metadata."""
    is_pdf = file_path.lower().endswith(".pdf")
    is_fillable = template_key not in STATIC_REFERENCE_TEMPLATE_KEYS
    supports_pdf_overlay = template_key == ERCIYES_CONTROL_FORM_KEY and is_pdf
    if template_key in STATIC_TEMPLATE_CATEGORIES:
        category = STATIC_TEMPLATE_CATEGORIES[template_key]
    elif template_key in {DEFAULT_TEMPLATE_KEY, ERCIYES_MANDATORY_FORM_KEY, ERCIYES_CONTROL_FORM_KEY}:
        category = "application_form"
    else:
        category = "other"
    return {
        "file_format": "pdf" if is_pdf else "docx",
        "is_fillable": is_fillable,
        "supports_pdf_overlay": supports_pdf_overlay,
        "category": category,
    }


def validate_static_pdf_template(pdf_bytes: bytes) -> list[str]:
    """Validate that a static PDF reference document (petition/guide) opens cleanly with PyMuPDF."""
    if not pdf_bytes or not pdf_bytes.lstrip().startswith(b"%PDF-"):
        raise ApiError(
            status_code=415,
            code="INVALID_PDF_TEMPLATE",
            message="Geçerli bir PDF belgesi yüklenmelidir.",
        )
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    except Exception as exc:
        raise ApiError(
            status_code=415,
            code="INVALID_PDF_TEMPLATE",
            message="Geçerli bir PDF belgesi yüklenmelidir.",
        ) from exc
    try:
        if len(doc) < 1:
            raise ApiError(
                status_code=415,
                code="INVALID_PDF_TEMPLATE",
                message="PDF belgesi en az 1 sayfa içermelidir.",
            )
    finally:
        doc.close()
    return []

REQUIRED_PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "student_name",
        "student_no",
        "department",
        "class_year",
        "phone",
        "email",
        "address",
        "period_id",
        "period_name",
        "start_date",
        "end_date",
        "work_days",
        "workday_mode",
        "company_name",
        "company_tax_no",
        "company_phone",
        "company_address",
        "supervisor_name",
        "application_date",
        "rule_version",
    }
)

OPTIONAL_PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "company_email",
        "tc_kimlik_masked",
        "notes",
    }
)

ERCIYES_MANDATORY_REQUIRED_PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "student_name",
        "student_no",
        "academic_year",
        "email",
        "phone",
        "address",
        "work_days",
        "company_name",
        "company_address",
        "company_activity_area",
        "company_phone",
        "company_email",
        "start_date",
        "end_date",
        "weekly_work_days",
        "supervisor_name",
        "supervisor_title",
        "supervisor_email",
        "supervisor_phone",
    }
)

ERCIYES_CONTROL_REQUIRED_PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "student_name",
        "student_no",
        "application_date",
        "has_previous_internship_no_box",
        "has_previous_internship_yes_box",
        "checklist_docs_box",
        "checklist_company_agreement_box",
        "checklist_engineer_box",
    }
)

ERCIYES_CONTROL_OPTIONAL_PLACEHOLDERS: frozenset[str] = frozenset(
    {
        "prev_internship_1_company",
        "prev_internship_1_days",
        "prev_internship_2_company",
        "prev_internship_2_days",
        "checklist_rejected_resubmission_box",
        "checklist_same_company_approval_box",
    }
)

TEMPLATE_REQUIRED_PLACEHOLDERS: dict[str, frozenset[str]] = {
    DEFAULT_TEMPLATE_KEY: REQUIRED_PLACEHOLDERS,
    ERCIYES_MANDATORY_FORM_KEY: ERCIYES_MANDATORY_REQUIRED_PLACEHOLDERS,
    ERCIYES_CONTROL_FORM_KEY: ERCIYES_CONTROL_REQUIRED_PLACEHOLDERS,
}

ALLOWED_PLACEHOLDERS: frozenset[str] = (
    REQUIRED_PLACEHOLDERS
    | OPTIONAL_PLACEHOLDERS
    | ERCIYES_MANDATORY_REQUIRED_PLACEHOLDERS
    | ERCIYES_CONTROL_REQUIRED_PLACEHOLDERS
    | ERCIYES_CONTROL_OPTIONAL_PLACEHOLDERS
)

PLACEHOLDER_PATTERN = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")


def compute_sha256_prefixed(data: bytes) -> str:
    """Return 'sha256:<hex>' digest matching document_templates checksum format."""
    return f"sha256:{hashlib.sha256(data).hexdigest()}"


def _open_docx(docx_bytes: bytes) -> DocxDocument:
    if not docx_bytes:
        raise ApiError(
            status_code=415,
            code="INVALID_DOCX_TEMPLATE",
            message="Geçerli bir .docx şablon dosyası yüklenmelidir.",
        )
    try:
        return Document(io.BytesIO(docx_bytes))
    except (BadZipFile, PackageNotFoundError, KeyError, ValueError, OSError) as exc:
        raise ApiError(
            status_code=415,
            code="INVALID_DOCX_TEMPLATE",
            message="Geçerli bir .docx şablon dosyası yüklenmelidir.",
        ) from exc


def _iter_table_paragraphs(
    tables: list[Table],
    *,
    seen_cells: set[object],
    seen_paragraphs: set[object],
) -> Iterator[Paragraph]:
    for table in tables:
        for row in table.rows:
            for cell in row.cells:
                cell_obj: _Cell = cell
                # Hold actual lxml element proxies (not id()) so GC cannot reuse proxy addresses.
                tc_el = cell_obj._tc
                if tc_el in seen_cells:
                    continue
                seen_cells.add(tc_el)
                for paragraph in cell_obj.paragraphs:
                    p_el = paragraph._p
                    if p_el not in seen_paragraphs:
                        seen_paragraphs.add(p_el)
                        yield paragraph
                if cell_obj.tables:
                    yield from _iter_table_paragraphs(
                        cell_obj.tables,
                        seen_cells=seen_cells,
                        seen_paragraphs=seen_paragraphs,
                    )


def _iter_textbox_paragraphs(
    root_element: object,
    parent: Any,
    *,
    seen_paragraphs: set[object],
) -> Iterator[Paragraph]:
    """Yield paragraphs inside Word TextBoxes (w:txbxContent, both Choice and Fallback)."""
    iter_fn = getattr(root_element, "iter", None)
    if iter_fn is None:
        return
    for txbx in iter_fn(qn("w:txbxContent")):
        for p_el in txbx.iter(qn("w:p")):
            if p_el not in seen_paragraphs:
                seen_paragraphs.add(p_el)
                yield Paragraph(p_el, parent)


def _iter_all_paragraphs(doc: DocxDocument) -> Iterator[Paragraph]:
    seen_paragraphs: set[object] = set()
    seen_cells: set[object] = set()

    for paragraph in doc.paragraphs:
        p_el = paragraph._p
        if p_el not in seen_paragraphs:
            seen_paragraphs.add(p_el)
            yield paragraph

    yield from _iter_table_paragraphs(
        doc.tables,
        seen_cells=seen_cells,
        seen_paragraphs=seen_paragraphs,
    )

    yield from _iter_textbox_paragraphs(
        doc.element.body,
        doc,
        seen_paragraphs=seen_paragraphs,
    )

    for section in doc.sections:
        containers = (
            section.header,
            section.first_page_header,
            section.even_page_header,
            section.footer,
            section.first_page_footer,
            section.even_page_footer,
        )
        for container in containers:
            container_el = getattr(container, "_element", None)
            if container_el is None:
                continue
            for paragraph in container.paragraphs:
                p_el = paragraph._p
                if p_el not in seen_paragraphs:
                    seen_paragraphs.add(p_el)
                    yield paragraph
            if container.tables:
                yield from _iter_table_paragraphs(
                    container.tables,
                    seen_cells=seen_cells,
                    seen_paragraphs=seen_paragraphs,
                )
            yield from _iter_textbox_paragraphs(
                container_el,
                container,
                seen_paragraphs=seen_paragraphs,
            )


def extract_docx_placeholders(docx_bytes: bytes) -> list[str]:
    """Scan body paragraphs, nested tables, textboxes, headers, and footers for {{placeholder}} tags."""
    doc = _open_docx(docx_bytes)
    found: set[str] = set()
    for paragraph in _iter_all_paragraphs(doc):
        for match in PLACEHOLDER_PATTERN.findall(paragraph.text):
            found.add(match)
    return sorted(found)


def validate_template_placeholders(found: list[str], *, template_key: str) -> None:
    """Validate that required placeholders exist and no unknown placeholders are present."""
    found_set = set(found)
    unknown = sorted(found_set - ALLOWED_PLACEHOLDERS)
    if template_key in STATIC_REFERENCE_TEMPLATE_KEYS:
        if unknown:
            raise ApiError(
                status_code=422,
                code="TEMPLATE_PLACEHOLDERS_INVALID",
                message="Şablon yer tutucu (placeholder) doğrulamasından geçemedi.",
                details={"missing": [], "unknown": unknown},
            )
        return

    required = TEMPLATE_REQUIRED_PLACEHOLDERS.get(template_key)
    if required is not None:
        missing = sorted(required - found_set)
    else:
        missing = [] if found_set else ["<at_least_one_placeholder>"]

    if missing or unknown:
        raise ApiError(
            status_code=422,
            code="TEMPLATE_PLACEHOLDERS_INVALID",
            message="Şablon yer tutucu (placeholder) doğrulamasından geçemedi.",
            details={"missing": missing, "unknown": unknown},
        )


def render_docx_bytes(template_bytes: bytes, values: dict[str, str]) -> bytes:
    """Replace placeholders across all DOCX runs/paragraphs/tables/headers/footers in RAM."""
    doc = _open_docx(template_bytes)

    def _replace_match(match: re.Match[str]) -> str:
        key = match.group(1)
        if key in values:
            return values[key]
        return "" if key in ALLOWED_PLACEHOLDERS else match.group(0)

    for paragraph in _iter_all_paragraphs(doc):
        if "{{" not in paragraph.text:
            continue

        for run in paragraph.runs:
            if "{{" in run.text:
                run.text = PLACEHOLDER_PATTERN.sub(_replace_match, run.text)

        if "{{" in paragraph.text and PLACEHOLDER_PATTERN.search(paragraph.text):
            replaced = PLACEHOLDER_PATTERN.sub(_replace_match, paragraph.text)
            if paragraph.runs:
                paragraph.runs[0].text = replaced
                for extra_run in paragraph.runs[1:]:
                    extra_run.text = ""
            else:
                paragraph.text = replaced

    output = io.BytesIO()
    doc.save(output)
    return output.getvalue()


def convert_docx_bytes_to_pdf_tmpfs(
    docx_bytes: bytes,
    *,
    tmpfs_dir: str,
    timeout_seconds: int = 30,
) -> bytes:
    """Convert DOCX bytes to PDF in an isolated ephemeral tmpfs folder and clean up immediately."""
    lo_bin = shutil.which("libreoffice") or shutil.which("soffice")
    if not lo_bin:
        raise ApiError(
            status_code=503,
            code="PDF_CONVERSION_UNAVAILABLE",
            message="PDF dönüştürme servisi şu anda kullanılamıyor.",
        )

    base_dir = Path(tmpfs_dir)
    base_dir.mkdir(parents=True, exist_ok=True)
    work_dir = base_dir / f"doc_{uuid.uuid4().hex}"
    work_dir.mkdir(mode=0o700, exist_ok=False)

    try:
        profile_dir = work_dir / "lo_profile"
        input_path = work_dir / "document.docx"
        output_path = work_dir / "document.pdf"
        input_path.write_bytes(docx_bytes)

        env = {**os.environ, "HOME": str(work_dir)}
        try:
            completed = subprocess.run(
                [
                    lo_bin,
                    "--headless",
                    "--nologo",
                    "--nodefault",
                    "--nofirststartwizard",
                    f"-env:UserInstallation=file://{profile_dir.as_posix()}",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(work_dir),
                    str(input_path),
                ],
                capture_output=True,
                text=True,
                timeout=timeout_seconds,
                env=env,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ApiError(
                status_code=503,
                code="PDF_CONVERSION_FAILED",
                message="PDF dönüştürme işlemi zaman aşımına uğradı.",
            ) from exc

        if completed.returncode != 0 or not output_path.is_file():
            raise ApiError(
                status_code=503,
                code="PDF_CONVERSION_FAILED",
                message="Belge PDF formatına dönüştürülemedi.",
            )

        pdf_bytes = output_path.read_bytes()
        if not pdf_bytes.startswith(b"%PDF-"):
            raise ApiError(
                status_code=503,
                code="PDF_CONVERSION_FAILED",
                message="Oluşturulan PDF çıktısı doğrulanamadı.",
            )
        return pdf_bytes
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


_SERIF_FONT_CANDIDATES: tuple[str, ...] = (
    "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf",
    "/usr/share/fonts/TTF/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
)


def _fold_pdf_label(text: str) -> str:
    return (
        text.replace("İ", "i")
        .replace("I", "i")
        .replace("ı", "i")
        .replace("Ş", "s")
        .replace("ş", "s")
        .replace("Ğ", "g")
        .replace("ğ", "g")
        .replace("Ü", "u")
        .replace("ü", "u")
        .replace("Ö", "o")
        .replace("ö", "o")
        .replace("Ç", "c")
        .replace("ç", "c")
        .lower()
    )


def _resolve_serif_font_path() -> str | None:
    for candidate in _SERIF_FONT_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    return None


def _find_control_form_checkbox_rects(page: pymupdf.Page) -> list[pymupdf.Rect]:
    """Detect the 7 square checkbox rectangles ordered top-to-bottom on the control form."""
    rects: list[pymupdf.Rect] = []
    seen_keys: set[tuple[int, int]] = set()
    for drawing in page.get_drawings():
        rect = drawing.get("rect")
        if rect is None:
            continue
        if 14.0 <= rect.width <= 24.0 and 14.0 <= rect.height <= 24.0:
            key = (round(rect.x0 * 2), round(rect.y0 * 2))
            if key not in seen_keys:
                seen_keys.add(key)
                rects.append(rect)
    rects.sort(key=lambda r: (round(r.y0, 1), round(r.x0, 1)))
    return rects


def validate_erciyes_control_pdf_template(pdf_bytes: bytes) -> list[str]:
    """Validate that an uploaded PDF is a fillable Erciyes Staj Başvuru Kontrol Formu."""
    if not pdf_bytes or not pdf_bytes.lstrip().startswith(b"%PDF-"):
        raise ApiError(
            status_code=415,
            code="INVALID_PDF_TEMPLATE",
            message="Geçerli bir .pdf şablon dosyası yüklenmelidir.",
        )

    try:
        doc = pymupdf.open(stream=io.BytesIO(pdf_bytes), filetype="pdf")
    except Exception as exc:  # noqa: BLE001
        raise ApiError(
            status_code=415,
            code="INVALID_PDF_TEMPLATE",
            message="Yüklenen PDF şablonu açılamadı veya bozuk.",
        ) from exc

    try:
        if len(doc) < 1:
            raise ApiError(
                status_code=422,
                code="TEMPLATE_PLACEHOLDERS_INVALID",
                message="PDF şablonunda en az bir sayfa bulunmalıdır.",
            )
        page = doc[0]
        folded_text = re.sub(r"\s+", " ", _fold_pdf_label(page.get_text("text")))
        boxes = _find_control_form_checkbox_rects(page)
        if "staj basvuru kontrol formu" not in folded_text or len(boxes) < 7:
            raise ApiError(
                status_code=422,
                code="TEMPLATE_PLACEHOLDERS_INVALID",
                message=(
                    "Yüklenen PDF dosyası beklenen Erciyes Staj Başvuru Kontrol Formu "
                    "yapısına (7 onay kutucuğu ve başlık) uymuyor."
                ),
                details={"detected_checkbox_count": len(boxes)},
            )
    finally:
        doc.close()

    return sorted(ERCIYES_CONTROL_REQUIRED_PLACEHOLDERS | ERCIYES_CONTROL_OPTIONAL_PLACEHOLDERS)


def format_tr_date(raw_date: str) -> str:
    text = raw_date.strip()
    if not text:
        return ""
    try:
        parsed = DateType.fromisoformat(text)
        return parsed.strftime("%d.%m.%Y")
    except ValueError:
        return text


_format_tr_date = format_tr_date


def _draw_overlay_text(
    page: pymupdf.Page,
    *,
    rect_x0: float,
    baseline_y: float,
    max_width: float,
    text: str,
    fontname: str | None,
    font_obj: pymupdf.Font | None,
    base_size: float = 11.0,
) -> None:
    if not text:
        return
    fontsize = base_size
    if fontname and font_obj is not None:
        while fontsize > 7.5 and font_obj.text_length(text, fontsize=fontsize) > max_width:
            fontsize -= 0.5
        page.insert_text((rect_x0, baseline_y), text, fontsize=fontsize, fontname=fontname, color=(0, 0, 0))
    else:
        top = baseline_y - base_size - 2.0
        box = pymupdf.Rect(rect_x0, top, rect_x0 + max_width, baseline_y + 6.0)
        escaped = html_lib.escape(text)
        page.insert_htmlbox(
            box,
            f"<span style='font-family:serif;font-size:{fontsize}pt;color:#000000'>{escaped}</span>",
        )


def render_erciyes_control_pdf_bytes(
    template_pdf_bytes: bytes,
    values: dict[str, str],
    *,
    flags: dict[str, bool],
) -> bytes:
    """Fill checkbox interiors and form fields onto the original control PDF strictly in RAM."""
    if not template_pdf_bytes or not template_pdf_bytes.lstrip().startswith(b"%PDF-"):
        raise ApiError(
            status_code=500,
            code="TEMPLATE_INTEGRITY_ERROR",
            message="Aktif kontrol formu PDF şablonu okunamadı.",
        )

    doc = pymupdf.open(stream=io.BytesIO(template_pdf_bytes), filetype="pdf")
    try:
        page = doc[0]
        boxes = _find_control_form_checkbox_rects(page)
        if len(boxes) < 7:
            raise ApiError(
                status_code=500,
                code="TEMPLATE_INTEGRITY_ERROR",
                message="Kontrol formu onay kutucukları bulunamadı.",
            )

        font_path = _resolve_serif_font_path()
        fontname: str | None = None
        font_obj: pymupdf.Font | None = None
        if font_path is not None:
            page.insert_font(fontname="er_serif", fontfile=font_path)
            fontname = "er_serif"
            font_obj = pymupdf.Font(fontfile=font_path)

        ordered_flags = (
            not flags.get("has_previous_internship", False),
            bool(flags.get("has_previous_internship", False)),
            bool(flags.get("checklist_docs_completed", False)),
            bool(flags.get("checklist_company_agreement", False)),
            bool(flags.get("checklist_engineer_present", False)),
            bool(flags.get("checklist_rejected_resubmission", False)),
            bool(flags.get("checklist_same_company_approval", False)),
        )
        for box_rect, checked in zip(boxes[:7], ordered_flags):
            if not checked:
                continue
            inner = pymupdf.Rect(
                box_rect.x0 + 2.6,
                box_rect.y0 + 2.6,
                box_rect.x1 - 2.6,
                box_rect.y1 - 2.6,
            )
            page.draw_rect(
                inner,
                color=(0.12, 0.12, 0.12),
                fill=(0.12, 0.12, 0.12),
                width=0.4,
                radius=0.18,
            )

        # Previous internship 1 & 2 text overlays over dotted lines (when provided)
        staj_yeri_hits = sorted(page.search_for("Staj yeri:"), key=lambda r: r.x0)
        kabul_gun_hits = sorted(page.search_for("Kabul gün sayısı:"), key=lambda r: r.x0)

        prev1_company = values.get("prev_internship_1_company", "").strip()
        prev1_days = values.get("prev_internship_1_days", "").strip()
        prev2_company = values.get("prev_internship_2_company", "").strip()
        prev2_days = values.get("prev_internship_2_days", "").strip()

        def _fill_dotted_slot(
            hits: list[pymupdf.Rect],
            idx: int,
            fallback_rect: pymupdf.Rect,
            text_val: str,
            right_limit: float,
            max_width: float,
        ) -> None:
            if not text_val:
                return
            if idx < len(hits):
                lbl = hits[idx]
                cover = pymupdf.Rect(lbl.x1 + 1.5, lbl.y0 + 0.5, right_limit, lbl.y1 + 0.5)
                start_x = lbl.x1 + 3.5
                base_y = lbl.y1 - 2.4
            else:
                cover = fallback_rect
                start_x = fallback_rect.x0 + 2.0
                base_y = fallback_rect.y1 - 3.5
            page.draw_rect(cover, color=None, fill=(1, 1, 1), overlay=True)
            _draw_overlay_text(
                page,
                rect_x0=start_x,
                baseline_y=base_y,
                max_width=max_width,
                text=text_val,
                fontname=fontname,
                font_obj=font_obj,
                base_size=10.5,
            )

        _fill_dotted_slot(
            staj_yeri_hits,
            0,
            pymupdf.Rect(123.0, 277.0, 307.0, 292.0),
            prev1_company,
            307.0,
            180.0,
        )
        _fill_dotted_slot(
            kabul_gun_hits,
            0,
            pymupdf.Rect(166.0, 304.5, 303.0, 319.5),
            prev1_days,
            303.0,
            132.0,
        )
        _fill_dotted_slot(
            staj_yeri_hits,
            1,
            pymupdf.Rect(364.0, 277.0, 548.0, 292.0),
            prev2_company,
            548.0,
            180.0,
        )
        _fill_dotted_slot(
            kabul_gun_hits,
            1,
            pymupdf.Rect(407.0, 304.5, 544.0, 319.5),
            prev2_days,
            544.0,
            132.0,
        )

        # Bottom-right student signature block (leave "İmza:" blank for wet signature)
        formatted_date = _format_tr_date(values.get("application_date", ""))
        bottom_fields = (
            ("Tarih:", formatted_date, 368.0, 662.0),
            ("Öğrenci no:", values.get("student_no", "").strip(), 395.0, 701.5),
            ("İsim Soyisim:", values.get("student_name", "").strip(), 405.0, 721.5),
        )
        for label, field_val, fb_x, fb_y in bottom_fields:
            if not field_val:
                continue
            hits = page.search_for(label)
            if hits:
                lbl = hits[-1]
                x0 = lbl.x1 + 5.0
                base_y = lbl.y1 - 2.4
            else:
                x0 = fb_x
                base_y = fb_y
            _draw_overlay_text(
                page,
                rect_x0=x0,
                baseline_y=base_y,
                max_width=565.0 - x0,
                text=field_val,
                fontname=fontname,
                font_obj=font_obj,
                base_size=11.5,
            )

        return doc.tobytes(deflate=True)
    finally:
        doc.close()
