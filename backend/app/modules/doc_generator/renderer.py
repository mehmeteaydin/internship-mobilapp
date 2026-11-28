from __future__ import annotations

import hashlib
import io
import os
import re
import shutil
import subprocess
import uuid
from collections.abc import Iterator
from pathlib import Path
from zipfile import BadZipFile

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
    parent: object,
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
