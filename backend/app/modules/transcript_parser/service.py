from __future__ import annotations

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import ApiError
from app.core.hmac_tokens import (
    compute_canonical_snapshot_hash,
    issue_document_authorization_token,
    issue_transcript_analysis_token,
    verify_transcript_analysis_token,
)
from app.modules.academic_calendar.service import AcademicCalendarService
from app.modules.rules_engine.evaluator import evaluate_eligibility, istanbul_today
from app.modules.rules_engine.schemas import (
    CourseRecordInput,
    RuleConfigV31,
    StudentEligibilityInput,
)
from app.modules.rules_engine.service import CourseAliasService, RulesEngineService
from app.modules.transcript_parser.diff import (
    compute_snapshot_diff,
    normalize_snapshot_for_hash,
)
from app.modules.transcript_parser.parser import parse_transcript_pdf
from app.modules.transcript_parser.schemas import (
    CourseAliasMatch,
    CourseSnapshot,
    EligibilityEvaluateRequest,
    EligibilityEvaluateResponse,
    TranscriptAnalyzeResponse,
)


def _to_course_record(cs: CourseSnapshot) -> CourseRecordInput | None:
    if not cs.detected and not cs.grade:
        return None
    return CourseRecordInput(
        grade=cs.grade,
        passed_academic_year_index=cs.passed_academic_year_index,
        passed_term=cs.passed_term,
        retake_note=cs.retake_note,
    )


class TranscriptEligibilityService:
    """Zero-retention transcript parsing and two-stage HMAC eligibility service."""

    def __init__(self, db: AsyncSession, settings: Settings) -> None:
        self.db = db
        self.settings = settings

    async def analyze_transcript_pdf(self, pdf_bytes: bytes) -> TranscriptAnalyzeResponse:
        alias_rows = await CourseAliasService(self.db).list_aliases(include_inactive=False)
        aliases = [
            CourseAliasMatch(
                course_type=row.course_type,  # type: ignore[arg-type]
                course_code=row.course_code,
                course_name_alias=row.course_name_alias,
            )
            for row in alias_rows
        ]

        try:
            parsed = await asyncio.wait_for(
                asyncio.to_thread(
                    parse_transcript_pdf,
                    pdf_bytes,
                    aliases=aliases,
                    max_bytes=self.settings.max_upload_bytes,
                    max_pages=self.settings.max_pdf_pages,
                ),
                timeout=self.settings.pdf_parse_timeout_seconds,
            )
        except TimeoutError as exc:
            raise ApiError(
                status_code=504,
                code="PDF_PARSE_TIMEOUT",
                message="PDF ayrıştırma süresi aşıldı. Lütfen tekrar deneyin.",
            ) from exc
        analysis_hash = compute_canonical_snapshot_hash(
            normalize_snapshot_for_hash(parsed.snapshot)
        )
        token = issue_transcript_analysis_token(
            analysis_hash=analysis_hash,
            keys=self.settings.hmac_keys,
            active_kid=self.settings.hmac_active_kid,
            computed_class_year=parsed.computed_class_year,
            expire_minutes=self.settings.transcript_token_expire_minutes,
        )
        return TranscriptAnalyzeResponse(
            source_format=parsed.source_format,
            parser_snapshot=parsed.snapshot,
            analysis_hash=analysis_hash,
            transcript_analysis_token=token,
            token_expires_in_seconds=self.settings.transcript_token_expire_minutes * 60,
            requires_student_confirmation=True,
            low_confidence_fields=parsed.low_confidence_fields,
            warnings=parsed.warnings,
        )

    async def evaluate_student_eligibility(
        self,
        payload: EligibilityEvaluateRequest,
    ) -> EligibilityEvaluateResponse:
        parser_hash = compute_canonical_snapshot_hash(
            normalize_snapshot_for_hash(payload.parser_snapshot)
        )
        analysis_claims = verify_transcript_analysis_token(
            payload.transcript_analysis_token,
            keys=self.settings.hmac_keys,
            expected_analysis_hash=parser_hash,
        )

        # Server-side diff prevents clients from forging verification/declaration flags.
        modified_fields = compute_snapshot_diff(
            payload.parser_snapshot,
            payload.confirmed_snapshot,
        )
        # Picking the class year the server itself computed from the transcript is not a declaration.
        class_year_verified = (
            analysis_claims.computed_class_year is not None
            and payload.confirmed_snapshot.current_class_year
            == analysis_claims.computed_class_year
        )
        student_declared = any(
            field != "current_class_year" or not class_year_verified for field in modified_fields
        )
        declaration_badge = (
            "Öğrenci Beyanına Dayalı (Transkriptten Doğrulanmadı)"
            if student_declared
            else None
        )

        active_rs = await RulesEngineService(self.db).get_published_or_404()
        config = RuleConfigV31.model_validate(active_rs.config_json)

        eval_date = istanbul_today()
        current_class_year = payload.confirmed_snapshot.current_class_year
        all_periods = await AcademicCalendarService(self.db).list_periods()
        closed_period_ids: list[str] = []
        open_period_ids: set[str] = set()
        for period_type in ("SEM", "SUM"):
            matching = [
                p
                for p in all_periods
                if p.academic_year_index == current_class_year
                and p.period_type == period_type
            ]
            if matching and all(p.internship_end_date < eval_date for p in matching):
                closed_period_ids.append(f"Y{current_class_year}_{period_type}")
            # Documents need a calendar window that exists and has not ended (looked up by canonical id).
            open_period_ids.update(
                p.id
                for p in matching
                if p.id == f"Y{current_class_year}_{period_type}"
                and p.internship_end_date >= eval_date
            )

        student_input = StudentEligibilityInput(
            current_class_year=current_class_year,
            isg1=_to_course_record(payload.confirmed_snapshot.isg1),
            isg2=_to_course_record(payload.confirmed_snapshot.isg2),
            assume_in_progress_passed=payload.assume_in_progress_passed,
            only_internship_remaining=payload.confirmed_snapshot.only_internship_remaining,
            target_periods=payload.target_periods,
            evaluation_date=eval_date,
            exclude_past_periods=True,
            closed_period_ids=closed_period_ids,
        )
        eval_result = evaluate_eligibility(config, student_input)

        # Future class years stay visible for planning, but their dates are not announced yet,
        # so official forms are limited to open periods of the student's current class year.
        document_period_ids = [
            pid for pid in eval_result.eligible_period_ids if pid in open_period_ids
        ]

        document_authorized = (
            eval_result.overall_status == "ELIGIBLE"
            and payload.student_confirmed is True
            and not student_declared
            and len(document_period_ids) > 0
        )

        document_token: str | None = None
        document_expires_in: int | None = None
        if document_authorized:
            document_token = issue_document_authorization_token(
                analysis_hash=parser_hash,
                rule_set_id=active_rs.id,
                rule_version=active_rs.version_tag,
                eligible_period_ids=document_period_ids,
                keys=self.settings.hmac_keys,
                active_kid=self.settings.hmac_active_kid,
                expire_minutes=self.settings.document_token_expire_minutes,
            )
            document_expires_in = self.settings.document_token_expire_minutes * 60

        commission_guidance: str | None = None
        if student_declared:
            commission_guidance = (
                "Öğrenci beyanına dayalı veya manuel düzeltilmiş sonuçlarla otomatik resmî belge "
                "üretilemez; lütfen Bölüm Staj Komisyonuna danışın."
            )
        elif eval_result.overall_status in ("CONDITIONAL_ELIGIBLE", "REVIEW_REQUIRED"):
            commission_guidance = (
                "Koşullu veya inceleme gerektiren sonuçlarla otomatik resmî belge üretilemez; "
                "lütfen Bölüm Staj Komisyonuna danışın."
            )
        elif eval_result.overall_status == "ELIGIBLE" and not document_period_ids:
            commission_guidance = (
                "Staj yapmaya uygunsunuz; ancak bulunduğunuz sınıf için şu anda açık bir staj dönemi "
                "tanımlı değil. Dönem tarihleri açıklandığında belge oluşturabilirsiniz."
            )
        elif eval_result.overall_status == "ELIGIBLE" and not payload.student_confirmed:
            commission_guidance = (
                "Resmî belge yetkilendirmesi için tespit edilen bilgileri onaylamanız gerekir."
            )

        return EligibilityEvaluateResponse(
            rule_set_id=active_rs.id,
            rule_version=active_rs.version_tag,
            overall_status=eval_result.overall_status,
            active_profile=eval_result.active_profile,
            student_confirmed=payload.student_confirmed,
            student_declared=student_declared,
            modified_fields=modified_fields,
            declaration_badge=declaration_badge,
            document_authorized=document_authorized,
            document_authorization_token=document_token,
            document_token_expires_in_seconds=document_expires_in,
            eligible_period_ids=eval_result.eligible_period_ids,
            document_period_ids=document_period_ids,
            periods=eval_result.periods,
            assumptions=eval_result.assumptions,
            warnings=eval_result.warnings,
            informational_limits_note=eval_result.informational_limits_note,
            commission_guidance=commission_guidance,
        )
