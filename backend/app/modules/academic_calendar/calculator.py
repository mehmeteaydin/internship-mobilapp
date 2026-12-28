from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from app.core.errors import ApiError
from app.modules.academic_calendar.schemas import (
    CalculateDatesResponse,
    DayType,
    HolidayImpactItem,
    WorkdayMode,
)

_MAX_CALCULATION_SPAN_DAYS = 730
MIN_ADVANCE_APPLICATION_DAYS = 10


@dataclass(frozen=True, slots=True)
class HolidayEntry:
    date: date
    name: str
    day_type: DayType
    is_half_day: bool = False
    is_workday_override: bool = False


@dataclass(frozen=True, slots=True)
class PeriodWindow:
    id: str
    internship_start_date: date
    internship_end_date: date


def _evaluate_calendar_day(
    current: date,
    *,
    saturday_counted: bool,
    exclude_public_holidays: bool,
    count_half_day_public_holidays_as_full_workday: bool,
    holiday: HolidayEntry | None,
) -> tuple[bool, HolidayImpactItem | None, bool]:
    """Return (is_counted_workday, optional_holiday_impact, is_half_day_event)."""
    weekday = current.weekday()
    if weekday == 6:
        return False, None, False
    if weekday == 5 and not saturday_counted:
        return False, None, False

    if holiday is None:
        return True, None, False

    if holiday.is_workday_override:
        impact = (
            HolidayImpactItem(
                date=holiday.date,
                name=holiday.name,
                day_type=holiday.day_type,
                is_half_day=holiday.is_half_day,
                counted_as_workday=True,
                note="İdari/komisyon kararıyla tam iş günü sayıldı.",
            )
            if holiday.is_half_day
            else None
        )
        return True, impact, holiday.is_half_day

    if holiday.day_type == "UNIVERSITY_ADMIN_HOLIDAY":
        return (
            False,
            HolidayImpactItem(
                date=holiday.date,
                name=holiday.name,
                day_type=holiday.day_type,
                is_half_day=holiday.is_half_day,
                counted_as_workday=False,
                note="Üniversite idari tatili nedeniyle iş günü sayılmadı.",
            ),
            False,
        )

    if not exclude_public_holidays:
        impact = (
            HolidayImpactItem(
                date=holiday.date,
                name=holiday.name,
                day_type=holiday.day_type,
                is_half_day=holiday.is_half_day,
                counted_as_workday=True,
                note="Genel tatil düşümü kapalı olduğu için iş günü sayıldı.",
            )
            if holiday.is_half_day
            else None
        )
        return True, impact, holiday.is_half_day

    if holiday.is_half_day:
        if count_half_day_public_holidays_as_full_workday:
            return (
                True,
                HolidayImpactItem(
                    date=holiday.date,
                    name=holiday.name,
                    day_type=holiday.day_type,
                    is_half_day=True,
                    counted_as_workday=True,
                    note="Yarım gün resmî tatil kural ayarı gereği 1 tam iş günü sayıldı.",
                ),
                True,
            )
        return (
            False,
            HolidayImpactItem(
                date=holiday.date,
                name=holiday.name,
                day_type=holiday.day_type,
                is_half_day=True,
                counted_as_workday=False,
                note="Yarım gün resmî tatil kural ayarı gereği iş günü sayılmadı.",
            ),
            True,
        )

    return (
        False,
        HolidayImpactItem(
            date=holiday.date,
            name=holiday.name,
            day_type=holiday.day_type,
            is_half_day=False,
            counted_as_workday=False,
            note="Tam gün resmî/dinî tatil nedeniyle iş günü sayılmadı.",
        ),
        False,
    )


def calculate_internship_dates(
    *,
    start_date: date,
    target_work_days: int = 20,
    workday_mode: WorkdayMode = 5,
    allow_saturday_workday: bool = False,
    exclude_public_holidays: bool = True,
    count_half_day_public_holidays_as_full_workday: bool = True,
    holidays: list[HolidayEntry] | None = None,
    period_window: PeriodWindow | None = None,
    reference_date: date | None = None,
    min_advance_application_days: int = MIN_ADVANCE_APPLICATION_DAYS,
) -> CalculateDatesResponse:
    """Deterministically compute inclusive internship end date excluding holidays & weekends."""
    warnings: list[str] = []
    saturday_counted = workday_mode == 6 and allow_saturday_workday
    if workday_mode == 6 and not allow_saturday_workday:
        warnings.append(
            "Cumartesi çalışması aktif kural setinde kapalı olduğu için 5 günlük iş haftası esas alındı."
        )

    holiday_map = {entry.date: entry for entry in (holidays or [])}
    excluded_holidays: list[HolidayImpactItem] = []
    half_day_holidays: list[HolidayImpactItem] = []

    counted = 0
    effective_start_date: date | None = None
    end_date: date | None = None
    current = start_date

    for _ in range(_MAX_CALCULATION_SPAN_DAYS):
        is_counted, impact, is_half_day = _evaluate_calendar_day(
            current,
            saturday_counted=saturday_counted,
            exclude_public_holidays=exclude_public_holidays,
            count_half_day_public_holidays_as_full_workday=(
                count_half_day_public_holidays_as_full_workday
            ),
            holiday=holiday_map.get(current),
        )
        if impact is not None:
            if is_half_day:
                half_day_holidays.append(impact)
            if not impact.counted_as_workday:
                excluded_holidays.append(impact)

        if is_counted:
            if effective_start_date is None:
                effective_start_date = current
                if effective_start_date > start_date:
                    warnings.append(
                        "Başlangıç tarihi iş günü olmadığı için sayım ilk geçerli iş gününden başlatıldı."
                    )
            counted += 1
            if counted == target_work_days:
                end_date = current
                break

        current += timedelta(days=1)

    if effective_start_date is None or end_date is None:
        raise ApiError(
            status_code=422,
            code="DATE_CALCULATION_OVERFLOW",
            message="Hedef iş günü sayısı izin verilen takvim aralığında tamamlanamadı.",
        )

    outside_official_window = False
    period_id: str | None = None
    if period_window is not None:
        period_id = period_window.id
        if (
            start_date < period_window.internship_start_date
            or end_date > period_window.internship_end_date
        ):
            outside_official_window = True
            warnings.append(
                f"Seçilen tarih aralığı resmî {period_window.id} staj penceresi "
                f"({period_window.internship_start_date.isoformat()} – "
                f"{period_window.internship_end_date.isoformat()}) dışındadır; bilgilendirme amaçlı uyarı üretildi."
            )

    if reference_date is not None:
        workdays_until_start = 0
        probe = reference_date
        while probe < effective_start_date:
            probe_counted, _, _ = _evaluate_calendar_day(
                probe,
                saturday_counted=saturday_counted,
                exclude_public_holidays=exclude_public_holidays,
                count_half_day_public_holidays_as_full_workday=(
                    count_half_day_public_holidays_as_full_workday
                ),
                holiday=holiday_map.get(probe),
            )
            if probe_counted:
                workdays_until_start += 1
            probe += timedelta(days=1)
        if workdays_until_start < min_advance_application_days:
            warnings.append(
                f"Bölüm staj ilkelerine göre başvuru belgeleri staj başlangıcından en az "
                f"{min_advance_application_days} iş günü önce teslim edilmelidir "
                f"(kalan süre: {workdays_until_start} iş günü)."
            )

    return CalculateDatesResponse(
        start_date=start_date,
        effective_start_date=effective_start_date,
        end_date=end_date,
        target_work_days=target_work_days,
        counted_work_days=counted,
        calendar_days_span=(end_date - start_date).days + 1,
        workday_mode_requested=workday_mode,
        saturday_counted=saturday_counted,
        excluded_holidays=excluded_holidays,
        half_day_holidays=half_day_holidays,
        period_id=period_id,
        outside_official_window=outside_official_window,
        warnings=warnings,
    )
