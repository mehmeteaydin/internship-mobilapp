from __future__ import annotations

from datetime import date

from app.modules.academic_calendar.calculator import (
    HolidayEntry,
    PeriodWindow,
    calculate_internship_dates,
)


def test_standard_20_workdays_mon_fri_without_holidays() -> None:
    start = date(2027, 6, 21)  # Monday
    assert start.weekday() == 0

    res = calculate_internship_dates(start_date=start, target_work_days=20, workday_mode=5)
    assert res.effective_start_date == date(2027, 6, 21)
    assert res.end_date == date(2027, 7, 16)  # Friday (4th week)
    assert res.counted_work_days == 20
    assert res.calendar_days_span == 26
    assert res.saturday_counted is False
    assert res.excluded_holidays == []
    assert res.warnings == []


def test_full_public_holiday_exclusion_shifts_end_date() -> None:
    start = date(2027, 6, 21)
    holidays = [
        HolidayEntry(
            date=date(2027, 7, 15),  # Thursday
            name="Demokrasi ve Millî Birlik Günü",
            day_type="PUBLIC_HOLIDAY",
            is_half_day=False,
        )
    ]
    res = calculate_internship_dates(
        start_date=start,
        target_work_days=20,
        workday_mode=5,
        holidays=holidays,
    )
    assert res.end_date == date(2027, 7, 19)  # Monday
    assert len(res.excluded_holidays) == 1
    assert res.excluded_holidays[0].date == date(2027, 7, 15)


def test_half_day_holiday_toggle_and_workday_override() -> None:
    start = date(2027, 10, 25)  # Monday
    holidays = [
        HolidayEntry(
            date=date(2027, 10, 28),  # Thursday (Arefe)
            name="Cumhuriyet Bayramı Arifesi",
            day_type="PUBLIC_HOLIDAY",
            is_half_day=True,
            is_workday_override=False,
        ),
        HolidayEntry(
            date=date(2027, 10, 29),  # Friday
            name="Cumhuriyet Bayramı",
            day_type="PUBLIC_HOLIDAY",
            is_half_day=False,
            is_workday_override=False,
        ),
    ]

    # Default: half-day counted as 1 full workday -> Mon, Tue, Wed, Thu(28)=4, Fri(29) skipped, Mon Nov 1=5
    res_default = calculate_internship_dates(
        start_date=start,
        target_work_days=5,
        count_half_day_public_holidays_as_full_workday=True,
        holidays=holidays,
    )
    assert res_default.end_date == date(2027, 11, 1)
    assert len(res_default.half_day_holidays) == 1
    assert res_default.half_day_holidays[0].counted_as_workday is True
    assert len(res_default.excluded_holidays) == 1

    # Half-day excluded -> ends Tue Nov 2
    res_excluded = calculate_internship_dates(
        start_date=start,
        target_work_days=5,
        count_half_day_public_holidays_as_full_workday=False,
        holidays=holidays,
    )
    assert res_excluded.end_date == date(2027, 11, 2)
    assert res_excluded.half_day_holidays[0].counted_as_workday is False
    assert len(res_excluded.excluded_holidays) == 2

    # is_workday_override forces counting even when half-day flag is False
    override_holidays = [
        HolidayEntry(
            date=date(2027, 10, 28),
            name="Cumhuriyet Bayramı Arifesi",
            day_type="PUBLIC_HOLIDAY",
            is_half_day=True,
            is_workday_override=True,
        ),
        holidays[1],
    ]
    res_override = calculate_internship_dates(
        start_date=start,
        target_work_days=5,
        count_half_day_public_holidays_as_full_workday=False,
        holidays=override_holidays,
    )
    assert res_override.end_date == date(2027, 11, 1)


def test_saturday_workday_mode_respects_rule_toggle_and_never_counts_sunday() -> None:
    start = date(2027, 6, 21)

    res_6day_allowed = calculate_internship_dates(
        start_date=start,
        target_work_days=20,
        workday_mode=6,
        allow_saturday_workday=True,
    )
    assert res_6day_allowed.saturday_counted is True
    assert res_6day_allowed.end_date == date(2027, 7, 13)  # Tuesday of 4th week
    assert res_6day_allowed.warnings == []

    res_6day_blocked = calculate_internship_dates(
        start_date=start,
        target_work_days=20,
        workday_mode=6,
        allow_saturday_workday=False,
    )
    assert res_6day_blocked.saturday_counted is False
    assert res_6day_blocked.end_date == date(2027, 7, 16)
    assert any("Cumartesi" in w for w in res_6day_blocked.warnings)


def test_university_admin_holiday_always_excluded_even_when_public_holidays_ignored() -> None:
    start = date(2027, 6, 21)
    holidays = [
        HolidayEntry(
            date=date(2027, 6, 23),
            name="Üniversite İdari Tatili",
            day_type="UNIVERSITY_ADMIN_HOLIDAY",
            is_half_day=False,
        )
    ]
    res = calculate_internship_dates(
        start_date=start,
        target_work_days=5,
        exclude_public_holidays=False,
        holidays=holidays,
    )
    assert res.end_date == date(2027, 6, 28)  # Skipped Wed 23, Sat 26, Sun 27 -> Mon 28
    assert len(res.excluded_holidays) == 1


def test_start_date_on_sunday_or_holiday_shifts_effective_start_date() -> None:
    sunday = date(2027, 6, 20)
    assert sunday.weekday() == 6

    res = calculate_internship_dates(
        start_date=sunday,
        target_work_days=5,
        holidays=[
            HolidayEntry(
                date=date(2027, 6, 21),
                name="Resmî Tatil",
                day_type="PUBLIC_HOLIDAY",
            )
        ],
    )
    assert res.effective_start_date == date(2027, 6, 22)  # Tuesday
    assert res.end_date == date(2027, 6, 28)  # Tue..Fri (4) + Mon 28 (5)
    assert any("Başlangıç tarihi" in w for w in res.warnings)


def test_official_period_window_emits_non_blocking_warning_when_outside() -> None:
    window = PeriodWindow(
        id="Y2_SUM",
        internship_start_date=date(2027, 6, 21),
        internship_end_date=date(2027, 9, 4),
    )

    inside = calculate_internship_dates(
        start_date=date(2027, 6, 21),
        target_work_days=20,
        period_window=window,
    )
    assert inside.period_id == "Y2_SUM"
    assert inside.outside_official_window is False
    assert inside.warnings == []

    outside = calculate_internship_dates(
        start_date=date(2027, 8, 23),
        target_work_days=20,
        period_window=window,
    )
    assert outside.period_id == "Y2_SUM"
    assert outside.outside_official_window is True
    assert outside.end_date == date(2027, 9, 17)
    assert any("Y2_SUM" in w for w in outside.warnings)


def test_ten_day_advance_application_notice_warning() -> None:
    # 2027-06-21 is Monday.
    # 2027-06-11 (Fri) is only 6 workdays before Monday 2027-06-21 (excludes Sat/Sun) -> warns!
    too_soon = calculate_internship_dates(
        start_date=date(2027, 6, 21),
        target_work_days=20,
        reference_date=date(2027, 6, 11),
    )
    assert any("en az 10 iş günü" in w for w in too_soon.warnings)

    # 2027-06-07 (Mon) -> 10 workdays before 2027-06-21 (Mon) -> no warning!
    on_time = calculate_internship_dates(
        start_date=date(2027, 6, 21),
        target_work_days=20,
        reference_date=date(2027, 6, 7),
    )
    assert on_time.warnings == []
