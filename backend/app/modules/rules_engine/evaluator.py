from __future__ import annotations

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

ISTANBUL_TZ = ZoneInfo("Europe/Istanbul")


def istanbul_today() -> date:
    """Return today's calendar date in Europe/Istanbul."""
    return datetime.now(ISTANBUL_TZ).date()

from app.modules.rules_engine.schemas import (
    ActiveProfile,
    CourseTerm,
    EligibilityEvaluationResult,
    EligibilityStatus,
    GradeCategory,
    PeriodEvaluation,
    PeriodOverride,
    PeriodType,
    ProfileScope,
    RuleConfigV31,
    StudentEligibilityInput,
)

_PERIOD_ID_RE = re.compile(r"^Y([1-9]\d*)_(SEM|SUM)$")

_PASSED_GRADES = {"AA", "BA", "BB", "CB", "CC", "G"}
_FAILED_GRADES = {"FF", "FD", "DZ", "GR"}
_AMBIGUOUS_GRADES = {"DC", "DD"}
_EXEMPT_GRADES = {"MU", "ET"}
_IN_PROGRESS_TOKENS = {"IN_PROGRESS", "DEVAM EDIYOR", "DEVAM", "SURUYOR"}

_INFORMATIONAL_LIMITS_NOTE = (
    "Dönem staj limitleri (SEM max 1, SUM max 2, Y1_SUM max 1) yalnızca bilgilendirme amaçlıdır; "
    "MVP kapsamında geçmiş/tamamlanmış staj (STJ) sayımı yapılmaz."
)


def classify_grade(raw_grade: str | None) -> GradeCategory:
    """Deterministically map a transcript letter/status grade to a rule category."""
    if raw_grade is None or not raw_grade.strip():
        return "NOT_TAKEN"

    normalized = (
        raw_grade.strip()
        .upper()
        .replace("İ", "I")
        .replace("Ğ", "G")
        .replace("Ü", "U")
        .replace("Ş", "S")
        .replace("Ö", "O")
        .replace("Ç", "C")
    )
    if normalized in _PASSED_GRADES:
        return "PASSED"
    if normalized in _FAILED_GRADES:
        return "FAILED"
    if normalized in _AMBIGUOUS_GRADES:
        return "AMBIGUOUS"
    if normalized in _EXEMPT_GRADES:
        return "EXEMPT_REVIEW"
    if normalized in _IN_PROGRESS_TOKENS:
        return "IN_PROGRESS"
    return "AMBIGUOUS"


def parse_period_id(period_id: str) -> tuple[int, PeriodType] | None:
    """Parse canonical period IDs such as Y1_SEM or Y5_SUM."""
    match = _PERIOD_ID_RE.match(period_id.strip())
    if match is None:
        return None
    year_index = int(match.group(1))
    period_type: PeriodType = match.group(2)  # type: ignore[assignment]
    return year_index, period_type


def default_max_count(config: RuleConfigV31, year_index: int, period_type: PeriodType) -> int:
    """Return informational internship slot limit for a given academic period."""
    if year_index == 1 and period_type == "SEM":
        return 0
    if year_index == 1 and period_type == "SUM":
        return config.limits.first_year_summer_max_count
    if period_type == "SEM":
        return config.limits.semester_max_count
    return config.limits.summer_max_count


def find_applicable_override(
    overrides: list[PeriodOverride],
    profile_scope: ProfileScope,
    year_index: int,
    period_type: PeriodType,
    eval_date: date,
) -> PeriodOverride | None:
    """Find active override for period; profile-specific scope (ISG1/ISG2) beats ALL."""
    active_matches = [
        ov
        for ov in overrides
        if ov.academic_year_index == year_index
        and ov.period_type == period_type
        and ov.effective_from <= eval_date
        and (ov.effective_until is None or eval_date <= ov.effective_until)
    ]
    if profile_scope != "ALL":
        for ov in active_matches:
            if ov.profile_scope == profile_scope:
                return ov
    for ov in active_matches:
        if ov.profile_scope == "ALL":
            return ov
    return None


def _is_after_or_at_term(
    year_index: int,
    period_type: PeriodType,
    passed_year: int,
    passed_term: CourseTerm,
) -> bool:
    if passed_term == "FALL":
        return year_index >= passed_year
    return year_index > passed_year or (year_index == passed_year and period_type == "SUM")


def _build_default_period_ids(max_year: int) -> list[str]:
    periods: list[str] = []
    for year in range(1, max_year + 1):
        periods.append(f"Y{year}_SEM")
        periods.append(f"Y{year}_SUM")
    return periods


def evaluate_eligibility(
    config: RuleConfigV31,
    student: StudentEligibilityInput,
) -> EligibilityEvaluationResult:
    """Run deterministic v3.1 internship eligibility rules without LLM or DB side effects."""
    eval_date = student.evaluation_date or istanbul_today()
    closed_set = set(student.closed_period_ids)
    isg1 = student.isg1
    isg2 = student.isg2
    cat1 = classify_grade(isg1.grade if isg1 is not None else None)
    cat2 = classify_grade(isg2.grade if isg2 is not None else None)

    assumptions: list[str] = []
    warnings: list[str] = []

    if isg1 is not None and isg1.retake_note:
        warnings.append(isg1.retake_note)
    if isg2 is not None and isg2.retake_note:
        warnings.append(isg2.retake_note)

    isg2_definite = (
        cat2 == "PASSED"
        and isg2 is not None
        and isg2.passed_academic_year_index is not None
        and isg2.passed_term is not None
    )
    isg1_definite = (
        cat1 == "PASSED"
        and isg1 is not None
        and isg1.passed_academic_year_index is not None
        and isg1.passed_term is not None
    )

    validity_years = config.global_toggles.isg1_validity_academic_years

    active_profile: ActiveProfile
    override_scope: ProfileScope = "ALL"
    pass_year: int | None = None
    pass_term: CourseTerm | None = None
    is_conditional = False
    is_review_profile = False
    is_no_isg = False

    if isg2_definite:
        assert isg2 is not None and isg2.passed_academic_year_index is not None and isg2.passed_term is not None
        active_profile = "ISG2"
        override_scope = "ISG2"
        pass_year = isg2.passed_academic_year_index
        pass_term = isg2.passed_term
        if cat1 in ("AMBIGUOUS", "EXEMPT_REVIEW"):
            warnings.append(
                "İSG 1 notu belirsiz olsa da İSG 2 kesin başarılı olduğu için uygunluk İSG 2 üzerinden hesaplandı."
            )
    elif isg1_definite:
        assert isg1 is not None and isg1.passed_academic_year_index is not None and isg1.passed_term is not None
        active_profile = "ISG1"
        override_scope = "ISG1"
        pass_year = isg1.passed_academic_year_index
        pass_term = isg1.passed_term
        if cat2 in ("AMBIGUOUS", "EXEMPT_REVIEW"):
            warnings.append(
                "İSG 2 notu belirsiz/muaf olduğundan yalnızca İSG 1 geçerlilik penceresindeki kesin uygunluk dönemleri açıldı."
            )
    elif student.assume_in_progress_passed and (cat2 == "IN_PROGRESS" or cat1 == "IN_PROGRESS"):
        is_conditional = True
        if cat2 == "IN_PROGRESS":
            assert isg2 is not None
            active_profile = "CONDITIONAL_ISG2"
            override_scope = "ISG2"
            pass_year = isg2.passed_academic_year_index or student.current_class_year
            pass_term = isg2.passed_term or "SPRING"
            assumptions.append(
                f"İSG 2 dersinin {pass_year}. sınıf {'Güz' if pass_term == 'FALL' else 'Bahar'} döneminde "
                "başarıyla geçileceği varsayıldı (koşullu simülasyon; resmî belge üretilemez)."
            )
        else:
            assert isg1 is not None
            active_profile = "CONDITIONAL_ISG1"
            override_scope = "ISG1"
            pass_year = isg1.passed_academic_year_index or student.current_class_year
            pass_term = isg1.passed_term or "FALL"
            assumptions.append(
                f"İSG 1 dersinin {pass_year}. sınıf {'Güz' if pass_term == 'FALL' else 'Bahar'} döneminde "
                "başarıyla geçileceği varsayıldı (koşullu simülasyon; resmî belge üretilemez)."
            )
    elif (
        student.only_internship_remaining
        or cat1 in ("AMBIGUOUS", "EXEMPT_REVIEW")
        or cat2 in ("AMBIGUOUS", "EXEMPT_REVIEW")
        or cat1 == "PASSED"
        or cat2 == "PASSED"
    ):
        active_profile = "REVIEW_REQUIRED"
        is_review_profile = True
        if student.only_internship_remaining:
            warnings.append(
                "Sadece stajı kalan öğrenci profili MVP kapsamında Bölüm Staj Komisyonu incelemesine yönlendirilir."
            )
        if cat1 == "AMBIGUOUS" or cat2 == "AMBIGUOUS":
            warnings.append(
                "DC/DD harf notu GANO olmadan otomatik değerlendirilmez; komisyon incelemesi gerekir."
            )
        if cat1 == "EXEMPT_REVIEW" or cat2 == "EXEMPT_REVIEW":
            warnings.append(
                "MU (muafiyet) kaydı otomatik yetki vermez; Bölüm Staj Komisyonu teyidi gerekir."
            )
        if (cat1 == "PASSED" and not isg1_definite) or (cat2 == "PASSED" and not isg2_definite):
            warnings.append(
                "Başarılı İSG kaydının geçildiği sınıf/dönem netleştirilemediği için komisyon incelemesi gerekir."
            )
    else:
        active_profile = "NONE"
        is_no_isg = True
        if cat1 == "IN_PROGRESS" or cat2 == "IN_PROGRESS":
            warnings.append(
                "Devam eden İSG dersi henüz geçilmedi. Koşullu simülasyon için 'Bu dersi geçeceğimi düşünüyorum' seçeneğini kullanabilirsiniz."
            )

    if student.target_periods is not None:
        period_ids = list(student.target_periods)
    else:
        max_year = max(4, student.current_class_year)
        if active_profile in ("ISG1", "CONDITIONAL_ISG1") and pass_year is not None:
            max_year = max(max_year, pass_year + validity_years - 1)
        elif active_profile in ("ISG2", "CONDITIONAL_ISG2") and pass_year is not None:
            max_year = max(max_year, 5, pass_year + 2)
        period_ids = _build_default_period_ids(max_year)

    evaluated_periods: list[PeriodEvaluation] = []
    for raw_period_id in period_ids:
        parsed = parse_period_id(raw_period_id)
        if parsed is None:
            evaluated_periods.append(
                PeriodEvaluation(
                    period_id=raw_period_id,
                    academic_year_index=None,
                    period_type=None,
                    status=config.undefined_period_policy,
                    max_count_info=0,
                    reason="Tanımsız dönem; varsayılan kural politikası gereği uygun değildir.",
                )
            )
            continue

        year_index, period_type = parsed
        period_id = f"Y{year_index}_{period_type}"
        max_count = default_max_count(config, year_index, period_type)

        # Hard invariant: Y1_SEM is unconditionally prohibited in MVP.
        if year_index == 1 and period_type == "SEM":
            evaluated_periods.append(
                PeriodEvaluation(
                    period_id=period_id,
                    academic_year_index=year_index,
                    period_type=period_type,
                    status="NOT_ELIGIBLE",
                    max_count_info=0,
                    reason="1. sınıf Sömestr (Y1_SEM) mutlak yasaktır (Özel Kural).",
                )
            )
            continue

        # Hard invariant: students who have not passed ISG cannot become ELIGIBLE via overrides.
        if is_no_isg:
            evaluated_periods.append(
                PeriodEvaluation(
                    period_id=period_id,
                    academic_year_index=year_index,
                    period_type=period_type,
                    status="NOT_ELIGIBLE",
                    max_count_info=0,
                    reason="İSG 1 veya İSG 2 geçilmediği için staj yapılamaz.",
                )
            )
            continue

        if student.exclude_past_periods:
            if year_index < student.current_class_year:
                evaluated_periods.append(
                    PeriodEvaluation(
                        period_id=period_id,
                        academic_year_index=year_index,
                        period_type=period_type,
                        status="NOT_ELIGIBLE",
                        max_count_info=0,
                        reason="Bu dönem geçmişte kaldı.",
                    )
                )
                continue
            if year_index == student.current_class_year and period_id in closed_set:
                evaluated_periods.append(
                    PeriodEvaluation(
                        period_id=period_id,
                        academic_year_index=year_index,
                        period_type=period_type,
                        status="NOT_ELIGIBLE",
                        max_count_info=0,
                        reason="Bu dönemin staj penceresi sona ermiştir.",
                    )
                )
                continue

        if is_review_profile:
            evaluated_periods.append(
                PeriodEvaluation(
                    period_id=period_id,
                    academic_year_index=year_index,
                    period_type=period_type,
                    status="REVIEW_REQUIRED",
                    max_count_info=max_count,
                    reason="Belirsiz not/muafiyet veya özel profil nedeniyle komisyon incelemesi gerekir.",
                )
            )
            continue

        assert pass_year is not None and pass_term is not None
        base_status: EligibilityStatus = "NOT_ELIGIBLE"
        base_reason = "Geçerlilik penceresi dışında."

        if active_profile in ("ISG2", "CONDITIONAL_ISG2"):
            if _is_after_or_at_term(year_index, period_type, pass_year, pass_term):
                base_status = "CONDITIONAL_ELIGIBLE" if is_conditional else "ELIGIBLE"
                base_reason = (
                    "Koşullu simülasyon: İSG 2 geçilirse süresiz uygun (resmî belge üretilemez)."
                    if is_conditional
                    else "İSG 2 geçiş sonrası ilk uygun dönemden itibaren süresiz uygundur (retroactive=false)."
                )
            else:
                base_reason = "İSG 2 geçişi öncesi dönem; geriye dönük staj açılamaz."
        else:
            end_year = pass_year + validity_years - 1
            in_start = _is_after_or_at_term(year_index, period_type, pass_year, pass_term)
            in_end = year_index <= end_year
            if not in_start:
                base_reason = "İSG 1 geçişi öncesi dönem."
            elif not in_end:
                base_reason = f"İSG 1 ({validity_years} yıllık) geçerlilik süresi dolmuştur."
            else:
                base_status = "CONDITIONAL_ELIGIBLE" if is_conditional else "ELIGIBLE"
                if is_conditional:
                    base_reason = (
                        "Koşullu simülasyon: İSG 1 geçilirse pencere içinde uygun (resmî belge üretilemez)."
                    )
                elif year_index == 1 and period_type == "SUM":
                    base_reason = f"Özel kural: 1. sınıf yaz döneminde en fazla {max_count} staj yapılabilir."
                else:
                    base_reason = f"İSG 1 geçerlilik penceresi içinde uygundur (bilgilendirme max {max_count})."

        override = find_applicable_override(
            config.period_overrides,
            override_scope,
            year_index,
            period_type,
            eval_date,
        )
        if override is not None:
            # Defense-in-depth: conditional simulation cannot become ELIGIBLE, and Y1_SEM cannot become ELIGIBLE.
            if not (
                (is_conditional and override.status == "ELIGIBLE")
                or (year_index == 1 and period_type == "SEM" and override.status == "ELIGIBLE")
            ):
                eff_max = (
                    override.max_count_info
                    if override.max_count_info is not None
                    else (0 if override.status == "NOT_ELIGIBLE" else max_count)
                )
                evaluated_periods.append(
                    PeriodEvaluation(
                        period_id=period_id,
                        academic_year_index=year_index,
                        period_type=period_type,
                        status=override.status,
                        max_count_info=eff_max,
                        reason=f"Override ({override.override_id}): {override.reason}",
                        overridden_by=override.override_id,
                    )
                )
                continue

        evaluated_periods.append(
            PeriodEvaluation(
                period_id=period_id,
                academic_year_index=year_index,
                period_type=period_type,
                status=base_status,
                max_count_info=max_count if base_status in ("ELIGIBLE", "CONDITIONAL_ELIGIBLE") else 0,
                reason=base_reason,
            )
        )

    eligible_period_ids = [
        p.period_id for p in evaluated_periods if p.status == "ELIGIBLE"
    ]
    if eligible_period_ids:
        overall_status: EligibilityStatus = "ELIGIBLE"
    elif any(p.status == "CONDITIONAL_ELIGIBLE" for p in evaluated_periods):
        overall_status = "CONDITIONAL_ELIGIBLE"
    elif any(p.status == "REVIEW_REQUIRED" for p in evaluated_periods):
        overall_status = "REVIEW_REQUIRED"
    else:
        overall_status = "NOT_ELIGIBLE"

    return EligibilityEvaluationResult(
        overall_status=overall_status,
        active_profile=active_profile,
        eligible_period_ids=eligible_period_ids,
        periods=evaluated_periods,
        assumptions=assumptions,
        warnings=warnings,
        informational_limits_note=_INFORMATIONAL_LIMITS_NOTE,
    )
