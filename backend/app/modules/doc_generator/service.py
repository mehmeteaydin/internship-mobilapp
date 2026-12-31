from __future__ import annotations

import asyncio
import hmac
import re
import uuid
import weakref
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.database import utcnow
from app.core.errors import ApiError
from app.core.hmac_tokens import verify_document_authorization_token
from app.modules.academic_calendar.schemas import CalculateDatesRequest
from app.modules.academic_calendar.service import AcademicCalendarService
from app.modules.admin_auth.audit import write_audit_log
from app.modules.doc_generator.models import DocumentTemplate
from app.modules.doc_generator.renderer import (
    ERCIYES_CONTROL_FORM_KEY,
    STATIC_REFERENCE_TEMPLATE_KEYS,
    compute_sha256_prefixed,
    convert_docx_bytes_to_pdf_tmpfs,
    extract_docx_placeholders,
    format_tr_date,
    render_docx_bytes,
    render_erciyes_control_pdf_bytes,
    validate_erciyes_control_pdf_template,
    validate_static_pdf_template,
    validate_template_placeholders,
)
from app.modules.doc_generator.schemas import DocumentGenerateRequest
from app.modules.rules_engine.evaluator import istanbul_today
from app.modules.rules_engine.service import RulesEngineService

_LIBREOFFICE_SEMAPHORES: weakref.WeakKeyDictionary[
    asyncio.AbstractEventLoop, dict[int, asyncio.Semaphore]
] = weakref.WeakKeyDictionary()


def _get_libreoffice_semaphore(limit: int) -> asyncio.Semaphore:
    effective_limit = max(1, limit)
    loop = asyncio.get_running_loop()
    per_loop = _LIBREOFFICE_SEMAPHORES.get(loop)
    if per_loop is None:
        per_loop = {}
        _LIBREOFFICE_SEMAPHORES[loop] = per_loop
    sem = per_loop.get(effective_limit)
    if sem is None:
        sem = asyncio.Semaphore(effective_limit)
        per_loop[effective_limit] = sem
    return sem


def _sanitize_filename_part(raw: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "_", raw.strip()).strip("._")
    return cleaned or "template"


class DocumentGeneratorService:
    """Admin template lifecycle + HMAC-gated zero-retention document generator."""

    def __init__(self, db: AsyncSession, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    def _storage_base_dir(self) -> Path:
        return Path(self.settings.templates_storage_dir).resolve()

    def _resolve_template_path(self, stored_path: str) -> Path:
        base_dir = self._storage_base_dir()
        raw_path = Path(stored_path)
        candidate = raw_path.resolve() if raw_path.is_absolute() else (base_dir / raw_path).resolve()
        if not candidate.is_relative_to(base_dir):
            raise ApiError(
                status_code=400,
                code="INVALID_TEMPLATE_PATH",
                message="Geçersiz şablon dosya yolu.",
            )
        return candidate

    def _read_verified_template_bytes(
        self,
        template: DocumentTemplate,
        *,
        mismatch_status: int = 409,
        mismatch_code: str = "TEMPLATE_CHECKSUM_MISMATCH",
    ) -> bytes:
        file_path = self._resolve_template_path(template.file_path)
        if not file_path.is_file():
            raise ApiError(
                status_code=404,
                code="TEMPLATE_FILE_MISSING",
                message="Şablon dosyası depolama alanında bulunamadı.",
            )
        data = file_path.read_bytes()
        actual_checksum = compute_sha256_prefixed(data)
        if not hmac.compare_digest(actual_checksum, template.checksum):
            raise ApiError(
                status_code=mismatch_status,
                code=mismatch_code,
                message="Şablon dosya bütünlük (checksum) doğrulaması başarısız oldu.",
            )
        return data

    async def list_templates(
        self,
        *,
        template_key: str | None = None,
        include_archived: bool = False,
    ) -> list[DocumentTemplate]:
        stmt = select(DocumentTemplate)
        if template_key is not None and template_key.strip():
            stmt = stmt.where(DocumentTemplate.template_key == template_key.strip())
        if not include_archived:
            stmt = stmt.where(DocumentTemplate.archived_at.is_(None))
        stmt = stmt.order_by(DocumentTemplate.is_active.desc(), DocumentTemplate.created_at.desc())
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_template_or_404(self, template_id: str) -> DocumentTemplate:
        template = await self.db.get(DocumentTemplate, template_id)
        if template is None:
            raise ApiError(
                status_code=404,
                code="TEMPLATE_NOT_FOUND",
                message="Belge şablonu bulunamadı.",
            )
        return template

    async def upload_template(
        self,
        *,
        template_key: str,
        name: str,
        version: str,
        filename: str | None,
        content: bytes,
        admin_id: str,
    ) -> DocumentTemplate:
        clean_key = template_key.strip()
        clean_name = name.strip()
        clean_version = version.strip()
        if not clean_key or not clean_name or not clean_version:
            raise ApiError(
                status_code=422,
                code="INVALID_TEMPLATE_METADATA",
                message="template_key, name ve version alanları boş olamaz.",
            )

        is_pdf_candidate = bool(
            (filename and filename.lower().endswith(".pdf"))
            or content.lstrip().startswith(b"%PDF-")
        )
        is_pdf_template = False
        if clean_key == ERCIYES_CONTROL_FORM_KEY and is_pdf_candidate:
            is_pdf_template = True
            placeholders = validate_erciyes_control_pdf_template(content)
        elif clean_key in STATIC_REFERENCE_TEMPLATE_KEYS and is_pdf_candidate:
            if filename and not filename.lower().endswith(".pdf"):
                raise ApiError(
                    status_code=415,
                    code="INVALID_PDF_TEMPLATE",
                    message="Bu şablon anahtarı için yalnızca .pdf dosyası yüklenebilir.",
                )
            is_pdf_template = True
            placeholders = validate_static_pdf_template(content)
        else:
            if filename and not filename.lower().endswith(".docx"):
                raise ApiError(
                    status_code=415,
                    code="INVALID_DOCX_TEMPLATE",
                    message="Yalnızca .docx uzantılı şablon dosyaları yüklenebilir.",
                )
            placeholders = extract_docx_placeholders(content)
            validate_template_placeholders(placeholders, template_key=clean_key)

        existing_stmt = select(DocumentTemplate).where(
            DocumentTemplate.template_key == clean_key,
            DocumentTemplate.version == clean_version,
        )
        if (await self.db.execute(existing_stmt)).scalar_one_or_none() is not None:
            raise ApiError(
                status_code=409,
                code="TEMPLATE_VERSION_EXISTS",
                message=f"'{clean_key}' için '{clean_version}' sürümü zaten mevcut.",
            )

        checksum = compute_sha256_prefixed(content)
        base_dir = self._storage_base_dir()
        base_dir.mkdir(parents=True, exist_ok=True)
        ext = "pdf" if is_pdf_template else "docx"
        safe_filename = (
            f"{_sanitize_filename_part(clean_key)}_"
            f"{_sanitize_filename_part(clean_version)}_"
            f"{uuid.uuid4().hex[:8]}.{ext}"
        )
        target_path = self._resolve_template_path(safe_filename)
        target_path.write_bytes(content)

        template = DocumentTemplate(
            id=str(uuid.uuid4()),
            template_key=clean_key,
            name=clean_name,
            version=clean_version,
            file_path=safe_filename,
            checksum=checksum,
            placeholders_json=placeholders,
            is_active=False,
            uploaded_by=admin_id,
        )

        try:
            self.db.add(template)
            await self.db.flush()
            await write_audit_log(
                self.db,
                admin_id=admin_id,
                action="template.uploaded",
                entity_type="document_template",
                entity_id=template.id,
                payload_summary={
                    "template_key": clean_key,
                    "version": clean_version,
                    "checksum": checksum,
                    "placeholder_count": len(placeholders),
                },
            )
            await self.db.commit()
            await self.db.refresh(template)
        except IntegrityError as exc:
            await self.db.rollback()
            target_path.unlink(missing_ok=True)
            raise ApiError(
                status_code=409,
                code="TEMPLATE_VERSION_EXISTS",
                message=f"'{clean_key}' için '{clean_version}' sürümü zaten mevcut.",
            ) from exc
        except Exception:
            await self.db.rollback()
            target_path.unlink(missing_ok=True)
            raise

        return template

    @staticmethod
    def _build_download_metadata(template: DocumentTemplate) -> tuple[str, str]:
        is_pdf = template.file_path.lower().endswith(".pdf")
        ext = "pdf" if is_pdf else "docx"
        media_type = (
            "application/pdf"
            if is_pdf
            else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        safe_name = (
            f"{_sanitize_filename_part(template.template_key)}_"
            f"{_sanitize_filename_part(template.version)}.{ext}"
        )
        return safe_name, media_type

    async def download_template(self, template_id: str) -> tuple[DocumentTemplate, bytes, str, str]:
        template = await self.get_template_or_404(template_id)
        data = self._read_verified_template_bytes(template)
        safe_name, media_type = self._build_download_metadata(template)
        return template, data, safe_name, media_type

    async def download_public_active_template(
        self, template_id: str
    ) -> tuple[DocumentTemplate, bytes, str, str]:
        template = await self.get_template_or_404(template_id)
        if not template.is_active or template.archived_at is not None:
            raise ApiError(
                status_code=404,
                code="TEMPLATE_NOT_FOUND",
                message="Aktif belge şablonu bulunamadı.",
                details={"template_id": template_id},
            )
        data = self._read_verified_template_bytes(
            template,
            mismatch_status=500,
            mismatch_code="TEMPLATE_INTEGRITY_ERROR",
        )
        safe_name, media_type = self._build_download_metadata(template)
        return template, data, safe_name, media_type

    async def activate_template(
        self,
        template_id: str,
        *,
        admin_id: str,
    ) -> DocumentTemplate:
        template = await self.get_template_or_404(template_id)
        if template.archived_at is not None:
            raise ApiError(
                status_code=409,
                code="TEMPLATE_ARCHIVED",
                message="Arşivlenmiş bir şablon aktifleştirilemez.",
            )

        data = self._read_verified_template_bytes(template)
        if template.file_path.lower().endswith(".pdf"):
            if template.template_key == ERCIYES_CONTROL_FORM_KEY:
                placeholders = validate_erciyes_control_pdf_template(data)
            elif template.template_key in STATIC_REFERENCE_TEMPLATE_KEYS:
                placeholders = validate_static_pdf_template(data)
            else:
                raise ApiError(
                    status_code=415,
                    code="INVALID_PDF_TEMPLATE",
                    message="Bu şablon anahtarı için PDF formatı desteklenmiyor.",
                )
        else:
            placeholders = extract_docx_placeholders(data)
            validate_template_placeholders(placeholders, template_key=template.template_key)

        siblings_stmt = select(DocumentTemplate).where(
            DocumentTemplate.template_key == template.template_key,
            DocumentTemplate.id != template.id,
            DocumentTemplate.is_active.is_(True),
            DocumentTemplate.archived_at.is_(None),
        )
        active_siblings = list((await self.db.execute(siblings_stmt)).scalars().all())
        now = utcnow()
        for sibling in active_siblings:
            sibling.is_active = False
            sibling.updated_at = now

        # Flush deactivation before activating target due to partial unique index uq_document_templates_active_key.
        await self.db.flush()

        template.is_active = True
        template.placeholders_json = placeholders
        template.updated_at = now

        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="template.activated",
            entity_type="document_template",
            entity_id=template.id,
            payload_summary={
                "template_key": template.template_key,
                "version": template.version,
                "deactivated_ids": [item.id for item in active_siblings],
            },
        )
        await self.db.commit()
        await self.db.refresh(template)
        return template

    async def archive_template(self, template_id: str, *, admin_id: str) -> None:
        template = await self.get_template_or_404(template_id)
        if template.is_active:
            raise ApiError(
                status_code=409,
                code="ACTIVE_TEMPLATE_CANNOT_ARCHIVE",
                message="Aktif şablon arşivlenemez. Önce başka bir şablonu aktifleştirin.",
            )
        if template.archived_at is not None:
            raise ApiError(
                status_code=409,
                code="TEMPLATE_ALREADY_ARCHIVED",
                message="Şablon zaten arşivlenmiş.",
            )

        now = utcnow()
        template.archived_at = now
        template.updated_at = now
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="template.archived",
            entity_type="document_template",
            entity_id=template.id,
            payload_summary={
                "template_key": template.template_key,
                "version": template.version,
            },
        )
        await self.db.commit()

    async def generate_document(
        self,
        payload: DocumentGenerateRequest,
        *,
        header_token: str | None = None,
    ) -> tuple[bytes, str, str]:
        raw_token = (payload.document_authorization_token or "").strip() or (
            header_token or ""
        ).strip()
        if not raw_token:
            raise ApiError(
                status_code=401,
                code="DOCUMENT_AUTHORIZATION_INVALID",
                message="Değerlendirme süreniz doldu, lütfen transkriptinizi yeniden doğrulayın.",
            )

        active_rs = await RulesEngineService(self.db).get_published_or_404()
        verify_document_authorization_token(
            raw_token,
            keys=self.settings.hmac_keys,
            active_rule_set_id=active_rs.id,
            active_rule_version=active_rs.version_tag,
            requested_period_id=payload.period_id,
        )

        if payload.template_key in STATIC_REFERENCE_TEMPLATE_KEYS:
            raise ApiError(
                status_code=422,
                code="TEMPLATE_NOT_FILLABLE",
                message="Bu resmî belge statik şablondur; doğrudan indirilerek kullanılmalıdır.",
                details={"template_key": payload.template_key},
            )

        tpl_stmt = (
            select(DocumentTemplate)
            .where(
                DocumentTemplate.template_key == payload.template_key,
                DocumentTemplate.is_active.is_(True),
                DocumentTemplate.archived_at.is_(None),
            )
            .limit(1)
        )
        active_template = (await self.db.execute(tpl_stmt)).scalar_one_or_none()
        if active_template is None:
            raise ApiError(
                status_code=404,
                code="ACTIVE_TEMPLATE_NOT_FOUND",
                message="Aktif belge şablonu bulunamadı.",
                details={"template_key": payload.template_key},
            )

        template_bytes = self._read_verified_template_bytes(
            active_template,
            mismatch_status=500,
            mismatch_code="TEMPLATE_INTEGRITY_ERROR",
        )

        app_date = payload.application_date or istanbul_today()
        requires_dates = payload.template_key in (
            "internship_application_form",
            "erciyes_mandatory_internship_form",
        )
        if requires_dates and (
            payload.start_date is None or payload.end_date is None or payload.work_days is None
        ):
            raise ApiError(
                status_code=422,
                code="DATES_REQUIRED",
                message="Staj başlangıç tarihi, bitiş tarihi ve iş günü sayısı zorunludur.",
            )

        if (
            payload.start_date is not None
            and payload.end_date is not None
            and payload.work_days is not None
        ):
            requested_mode = (
                6
                if (
                    str(payload.weekly_work_days or "").strip() == "6"
                    or (payload.workday_mode and "6" in payload.workday_mode)
                )
                else 5
            )
            calendar_service = AcademicCalendarService(self.db)
            if await calendar_service.find_period(payload.period_id) is None:
                raise ApiError(
                    status_code=422,
                    code="PERIOD_NOT_DEFINED",
                    message=(
                        f"'{payload.period_id}' dönemi akademik takvimde tanımlı değil; "
                        "bu dönem için belge oluşturulamaz."
                    ),
                    details={"period_id": payload.period_id},
                )
            calc = await calendar_service.calculate_dates(
                CalculateDatesRequest(
                    start_date=payload.start_date,
                    target_work_days=payload.work_days,
                    workday_mode=requested_mode,  # type: ignore[arg-type]
                    period_id=payload.period_id,
                    application_date=app_date,
                )
            )
            if requested_mode == 6 and not calc.saturday_counted:
                raise ApiError(
                    status_code=422,
                    code="SATURDAY_NOT_ALLOWED",
                    message="Aktif kural setinde Cumartesi çalışması kapalı olduğu için 6 günlük düzen seçilemez.",
                )
            if calc.effective_start_date != payload.start_date:
                raise ApiError(
                    status_code=422,
                    code="START_DATE_NOT_WORKDAY",
                    message="Staj başlangıç tarihi hafta sonu veya resmî tatil olamaz.",
                    details={
                        "provided_start_date": payload.start_date.isoformat(),
                        "expected_start_date": calc.effective_start_date.isoformat(),
                        "expected_start_date_tr": format_tr_date(
                            calc.effective_start_date.isoformat()
                        ),
                    },
                )
            if calc.end_date != payload.end_date or calc.counted_work_days != payload.work_days:
                raise ApiError(
                    status_code=422,
                    code="WORK_DAYS_MISMATCH",
                    message=(
                        f"Girilen bitiş tarihi ({format_tr_date(payload.end_date.isoformat())}) "
                        f"veya iş günü sayısı ({payload.work_days}) takvim hesabıyla uyuşmuyor; "
                        f"beklenen bitiş: {format_tr_date(calc.end_date.isoformat())}."
                    ),
                    details={
                        "expected_end_date": calc.end_date.isoformat(),
                        "expected_end_date_tr": format_tr_date(calc.end_date.isoformat()),
                        "expected_work_days": calc.counted_work_days,
                        "provided_end_date": payload.end_date.isoformat(),
                        "provided_work_days": payload.work_days,
                    },
                )
            if calc.outside_official_window:
                raise ApiError(
                    status_code=422,
                    code="DATE_OUTSIDE_PERIOD",
                    message=(
                        f"Seçilen staj tarihleri '{payload.period_id}' döneminin resmî "
                        "staj penceresi dışındadır."
                    ),
                    details={"period_id": payload.period_id},
                )

        weekly_days = (
            str(payload.weekly_work_days)
            if payload.weekly_work_days is not None
            else ("6" if payload.workday_mode and "6" in payload.workday_mode else "5")
        )
        has_prev_no = "☑" if not payload.has_previous_internship else "☐"
        has_prev_yes = "☑" if payload.has_previous_internship else "☐"
        box_docs = "☑" if bool(payload.checklist_docs_completed) else "☐"
        box_company = "☑" if bool(payload.checklist_company_agreement) else "☐"
        box_engineer = "☑" if bool(payload.checklist_engineer_present) else "☐"
        box_resub = "☑" if payload.checklist_rejected_resubmission else "☐"
        box_same_co = "☑" if payload.checklist_same_company_approval else "☐"

        values: dict[str, str] = {
            "student_name": payload.student_name,
            "student_no": payload.student_no,
            "department": payload.department or "",
            "class_year": str(payload.class_year) if payload.class_year is not None else "",
            "academic_year": payload.academic_year or "",
            "phone": payload.phone or "",
            "email": payload.email or "",
            "address": payload.address or "",
            "period_id": payload.period_id,
            "period_name": payload.period_name or "",
            "start_date": format_tr_date(payload.start_date.isoformat()) if payload.start_date else "",
            "end_date": format_tr_date(payload.end_date.isoformat()) if payload.end_date else "",
            "work_days": str(payload.work_days) if payload.work_days is not None else "",
            "workday_mode": payload.workday_mode or "",
            "weekly_work_days": weekly_days,
            "company_name": payload.company_name or "",
            "company_tax_no": payload.company_tax_no or "",
            "company_activity_area": payload.company_activity_area or "",
            "company_phone": payload.company_phone or "",
            "company_address": payload.company_address or "",
            "company_email": payload.company_email or "",
            "supervisor_name": payload.supervisor_name or "",
            "supervisor_title": payload.supervisor_title or "",
            "supervisor_email": payload.supervisor_email or "",
            "supervisor_phone": payload.supervisor_phone or "",
            "application_date": format_tr_date(app_date.isoformat()),
            "rule_version": active_rs.version_tag,
            "tc_kimlik_masked": payload.tc_kimlik_masked or "",
            "notes": payload.notes or "",
            "has_previous_internship_no_box": has_prev_no,
            "has_previous_internship_yes_box": has_prev_yes,
            "prev_internship_1_company": payload.prev_internship_1_company or "",
            "prev_internship_1_days": str(payload.prev_internship_1_days or ""),
            "prev_internship_2_company": payload.prev_internship_2_company or "",
            "prev_internship_2_days": str(payload.prev_internship_2_days or ""),
            "checklist_docs_box": box_docs,
            "checklist_company_agreement_box": box_company,
            "checklist_engineer_box": box_engineer,
            "checklist_rejected_resubmission_box": box_resub,
            "checklist_same_company_approval_box": box_same_co,
        }

        safe_period = _sanitize_filename_part(payload.period_id)
        if payload.template_key == "erciyes_mandatory_internship_form":
            file_stem = f"zorunlu_staj_formu_{safe_period}"
        elif payload.template_key == ERCIYES_CONTROL_FORM_KEY:
            file_stem = f"staj_kontrol_formu_{safe_period}"
        else:
            file_stem = f"staj_basvuru_{safe_period}"

        if active_template.file_path.lower().endswith(".pdf"):
            if payload.output_format != "pdf":
                raise ApiError(
                    status_code=422,
                    code="TEMPLATE_FORMAT_UNSUPPORTED",
                    message="Bu resmî şablon yalnızca PDF çıktısı desteklemektedir.",
                )
            pdf_bytes = await asyncio.to_thread(
                render_erciyes_control_pdf_bytes,
                template_bytes,
                values,
                flags={
                    "has_previous_internship": payload.has_previous_internship,
                    "checklist_docs_completed": bool(payload.checklist_docs_completed),
                    "checklist_company_agreement": bool(payload.checklist_company_agreement),
                    "checklist_engineer_present": bool(payload.checklist_engineer_present),
                    "checklist_rejected_resubmission": payload.checklist_rejected_resubmission,
                    "checklist_same_company_approval": payload.checklist_same_company_approval,
                },
            )
            return pdf_bytes, "application/pdf", f"{file_stem}.pdf"

        docx_bytes = await asyncio.to_thread(render_docx_bytes, template_bytes, values)

        if payload.output_format == "pdf":
            sem = _get_libreoffice_semaphore(self.settings.libreoffice_max_concurrency)
            try:
                await asyncio.wait_for(
                    sem.acquire(),
                    timeout=self.settings.libreoffice_queue_timeout_seconds,
                )
            except TimeoutError as exc:
                raise ApiError(
                    status_code=503,
                    code="SERVICE_BUSY",
                    message="Belge dönüştürme kuyruğu şu anda yoğun. Lütfen kısa süre sonra tekrar deneyin.",
                    details={"retry_after_seconds": 5},
                    headers={"Retry-After": "5"},
                ) from exc
            try:
                pdf_bytes = await asyncio.to_thread(
                    convert_docx_bytes_to_pdf_tmpfs,
                    docx_bytes,
                    tmpfs_dir=self.settings.tmpfs_dir,
                    timeout_seconds=self.settings.libreoffice_timeout_seconds,
                )
            finally:
                sem.release()
            return pdf_bytes, "application/pdf", f"{file_stem}.pdf"

        return (
            docx_bytes,
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            f"{file_stem}.docx",
        )
