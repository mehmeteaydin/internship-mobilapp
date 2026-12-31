from __future__ import annotations

import uuid
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import ApiError
from app.modules.academic_calendar.calculator import (
    HolidayEntry,
    PeriodWindow,
    calculate_internship_dates,
)
from app.modules.academic_calendar.models import AcademicPeriod, CalendarDay
from app.modules.academic_calendar.schemas import (
    AcademicPeriodCreateRequest,
    AcademicPeriodPatchRequest,
    CalculateDatesRequest,
    CalculateDatesResponse,
    CalendarDayCreateRequest,
    CalendarDayPatchRequest,
)
from app.modules.admin_auth.audit import write_audit_log
from app.modules.rules_engine.evaluator import istanbul_today
from app.modules.rules_engine.schemas import RuleConfigV31
from app.modules.rules_engine.service import RulesEngineService


class AcademicCalendarService:
    """CRUD and deterministic workday calculation service for academic periods & holidays."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_periods(self, *, academic_year: str | None = None) -> list[AcademicPeriod]:
        stmt = select(AcademicPeriod)
        if academic_year is not None:
            stmt = stmt.where(AcademicPeriod.academic_year == academic_year)
        stmt = stmt.order_by(
            AcademicPeriod.academic_year.asc(),
            AcademicPeriod.academic_year_index.asc(),
            AcademicPeriod.period_type.asc(),
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def find_period(self, period_id: str) -> AcademicPeriod | None:
        return await self.db.get(AcademicPeriod, period_id)

    async def get_period_or_404(self, period_id: str) -> AcademicPeriod:
        period = await self.db.get(AcademicPeriod, period_id)
        if period is None:
            raise ApiError(
                status_code=404,
                code="ACADEMIC_PERIOD_NOT_FOUND",
                message="Akademik staj dönemi bulunamadı.",
            )
        return period

    async def _ensure_unique_period(
        self,
        *,
        period_id: str,
        academic_year: str,
        academic_year_index: int,
        period_type: str,
        exclude_id: str | None = None,
    ) -> None:
        if exclude_id is None:
            existing_id = await self.db.get(AcademicPeriod, period_id)
            if existing_id is not None:
                raise ApiError(
                    status_code=409,
                    code="ACADEMIC_PERIOD_ALREADY_EXISTS",
                    message=f"'{period_id}' dönem ID'si zaten kayıtlı.",
                )

        stmt = select(AcademicPeriod).where(
            AcademicPeriod.academic_year == academic_year,
            AcademicPeriod.academic_year_index == academic_year_index,
            AcademicPeriod.period_type == period_type,
        )
        existing_tuple = (await self.db.execute(stmt)).scalar_one_or_none()
        if existing_tuple is not None and existing_tuple.id != exclude_id:
            raise ApiError(
                status_code=409,
                code="ACADEMIC_PERIOD_ALREADY_EXISTS",
                message=f"{academic_year} yılı Y{academic_year_index}_{period_type} dönemi zaten kayıtlı.",
            )

    async def create_period(
        self,
        payload: AcademicPeriodCreateRequest,
        *,
        admin_id: str,
    ) -> AcademicPeriod:
        if payload.id is not None:
            resolved_id = payload.id.strip()
        else:
            default_id = f"Y{payload.academic_year_index}_{payload.period_type}"
            existing = await self.db.get(AcademicPeriod, default_id)
            resolved_id = (
                default_id
                if existing is None
                else f"{payload.academic_year.strip()}-Y{payload.academic_year_index}_{payload.period_type}"
            )

        year_clean = payload.academic_year.strip()
        await self._ensure_unique_period(
            period_id=resolved_id,
            academic_year=year_clean,
            academic_year_index=payload.academic_year_index,
            period_type=payload.period_type,
        )

        period = AcademicPeriod(
            id=resolved_id,
            academic_year=year_clean,
            academic_year_index=payload.academic_year_index,
            period_type=payload.period_type,
            start_date=payload.start_date,
            end_date=payload.end_date,
            internship_start_date=payload.internship_start_date,
            internship_end_date=payload.internship_end_date,
        )
        self.db.add(period)
        await self.db.flush()
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="academic_period.created",
            entity_type="academic_periods",
            entity_id=period.id,
            payload_summary={
                "academic_year": period.academic_year,
                "academic_year_index": period.academic_year_index,
                "period_type": period.period_type,
            },
        )
        await self.db.commit()
        await self.db.refresh(period)
        return period

    async def update_period(
        self,
        period_id: str,
        payload: AcademicPeriodPatchRequest,
        *,
        admin_id: str,
    ) -> AcademicPeriod:
        period = await self.get_period_or_404(period_id)
        new_year = (
            payload.academic_year.strip()
            if payload.academic_year is not None
            else period.academic_year
        )
        new_idx = (
            payload.academic_year_index
            if payload.academic_year_index is not None
            else period.academic_year_index
        )
        new_type = payload.period_type if payload.period_type is not None else period.period_type

        await self._ensure_unique_period(
            period_id=period.id,
            academic_year=new_year,
            academic_year_index=new_idx,
            period_type=new_type,
            exclude_id=period.id,
        )

        new_start = payload.start_date if payload.start_date is not None else period.start_date
        new_end = payload.end_date if payload.end_date is not None else period.end_date
        new_int_start = (
            payload.internship_start_date
            if payload.internship_start_date is not None
            else period.internship_start_date
        )
        new_int_end = (
            payload.internship_end_date
            if payload.internship_end_date is not None
            else period.internship_end_date
        )
        if new_end < new_start:
            raise ApiError(
                status_code=422,
                code="VALIDATION_ERROR",
                message="Dönem bitiş tarihi başlangıç tarihinden önce olamaz.",
            )
        if new_int_end < new_int_start:
            raise ApiError(
                status_code=422,
                code="VALIDATION_ERROR",
                message="Staj bitiş tarihi staj başlangıç tarihinden önce olamaz.",
            )

        period.academic_year = new_year
        period.academic_year_index = new_idx
        period.period_type = new_type
        period.start_date = new_start
        period.end_date = new_end
        period.internship_start_date = new_int_start
        period.internship_end_date = new_int_end
        await self.db.flush()

        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="academic_period.updated",
            entity_type="academic_periods",
            entity_id=period.id,
            payload_summary={"academic_year": period.academic_year},
        )
        await self.db.commit()
        await self.db.refresh(period)
        return period

    async def delete_period(self, period_id: str, *, admin_id: str) -> None:
        period = await self.get_period_or_404(period_id)
        summary = {"academic_year": period.academic_year, "period_type": period.period_type}
        await self.db.delete(period)
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="academic_period.deleted",
            entity_type="academic_periods",
            entity_id=period_id,
            payload_summary=summary,
        )
        await self.db.commit()

    async def list_calendar_days(self, *, year: int | None = None) -> list[CalendarDay]:
        stmt = select(CalendarDay)
        if year is not None:
            stmt = stmt.where(
                CalendarDay.date >= date(year, 1, 1),
                CalendarDay.date <= date(year, 12, 31),
            )
        stmt = stmt.order_by(CalendarDay.date.asc())
        return list((await self.db.execute(stmt)).scalars().all())

    async def get_calendar_day_or_404(self, day_id: str) -> CalendarDay:
        day = await self.db.get(CalendarDay, day_id)
        if day is None:
            raise ApiError(
                status_code=404,
                code="CALENDAR_DAY_NOT_FOUND",
                message="Tatil günü kaydı bulunamadı.",
            )
        return day

    async def _ensure_unique_calendar_date(
        self,
        day_date: date,
        *,
        exclude_id: str | None = None,
    ) -> None:
        stmt = select(CalendarDay).where(CalendarDay.date == day_date)
        existing = (await self.db.execute(stmt)).scalar_one_or_none()
        if existing is not None and existing.id != exclude_id:
            raise ApiError(
                status_code=409,
                code="CALENDAR_DAY_ALREADY_EXISTS",
                message=f"{day_date.isoformat()} tarihi için zaten bir takvim kaydı mevcut.",
            )

    async def create_calendar_day(
        self,
        payload: CalendarDayCreateRequest,
        *,
        admin_id: str,
    ) -> CalendarDay:
        await self._ensure_unique_calendar_date(payload.date)
        day = CalendarDay(
            id=str(uuid.uuid4()),
            date=payload.date,
            name=payload.name.strip(),
            day_type=payload.day_type,
            is_half_day=payload.is_half_day,
            is_workday_override=payload.is_workday_override,
            source=payload.source.strip(),
        )
        self.db.add(day)
        await self.db.flush()
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="calendar_day.created",
            entity_type="calendar_days",
            entity_id=day.id,
            payload_summary={"date": day.date.isoformat(), "name": day.name},
        )
        await self.db.commit()
        await self.db.refresh(day)
        return day

    async def update_calendar_day(
        self,
        day_id: str,
        payload: CalendarDayPatchRequest,
        *,
        admin_id: str,
    ) -> CalendarDay:
        day = await self.get_calendar_day_or_404(day_id)
        if payload.date is not None:
            await self._ensure_unique_calendar_date(payload.date, exclude_id=day.id)
            day.date = payload.date
        if payload.name is not None:
            day.name = payload.name.strip()
        if payload.day_type is not None:
            day.day_type = payload.day_type
        if payload.is_half_day is not None:
            day.is_half_day = payload.is_half_day
        if payload.is_workday_override is not None:
            day.is_workday_override = payload.is_workday_override
        if payload.source is not None:
            day.source = payload.source.strip()
        await self.db.flush()

        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="calendar_day.updated",
            entity_type="calendar_days",
            entity_id=day.id,
            payload_summary={"date": day.date.isoformat(), "name": day.name},
        )
        await self.db.commit()
        await self.db.refresh(day)
        return day

    async def delete_calendar_day(self, day_id: str, *, admin_id: str) -> None:
        day = await self.get_calendar_day_or_404(day_id)
        summary = {"date": day.date.isoformat(), "name": day.name}
        await self.db.delete(day)
        await write_audit_log(
            self.db,
            admin_id=admin_id,
            action="calendar_day.deleted",
            entity_type="calendar_days",
            entity_id=day_id,
            payload_summary=summary,
        )
        await self.db.commit()

    async def calculate_dates(self, payload: CalculateDatesRequest) -> CalculateDatesResponse:
        exclude_public_holidays = True
        allow_saturday_workday = False
        count_half_day_as_full = True

        published = await RulesEngineService(self.db).get_published_rule_set()
        if published is not None:
            cfg = RuleConfigV31.model_validate(published.config_json)
            exclude_public_holidays = cfg.global_toggles.exclude_public_holidays
            allow_saturday_workday = cfg.global_toggles.allow_saturday_workday
            count_half_day_as_full = cfg.global_toggles.count_half_day_public_holidays_as_full_workday

        reference_date = payload.application_date or istanbul_today()
        horizon_start = min(payload.start_date, reference_date)
        horizon_end = payload.start_date + timedelta(days=730)
        day_rows = (
            await self.db.execute(
                select(CalendarDay).where(
                    CalendarDay.date >= horizon_start,
                    CalendarDay.date <= horizon_end,
                )
            )
        ).scalars().all()
        holidays = [
            HolidayEntry(
                date=row.date,
                name=row.name,
                day_type=row.day_type,  # type: ignore[arg-type]
                is_half_day=row.is_half_day,
                is_workday_override=row.is_workday_override,
            )
            for row in day_rows
        ]

        period_window: PeriodWindow | None = None
        extra_warnings: list[str] = []
        if payload.period_id:
            period = await self.db.get(AcademicPeriod, payload.period_id)
            if period is not None:
                period_window = PeriodWindow(
                    id=period.id,
                    internship_start_date=period.internship_start_date,
                    internship_end_date=period.internship_end_date,
                )
            else:
                extra_warnings.append(
                    f"'{payload.period_id}' dönem penceresi takvimde tanımlı olmadığı için resmî aralık kontrolü yapılamadı."
                )

        result = calculate_internship_dates(
            start_date=payload.start_date,
            target_work_days=payload.target_work_days,
            workday_mode=payload.workday_mode,
            allow_saturday_workday=allow_saturday_workday,
            exclude_public_holidays=exclude_public_holidays,
            count_half_day_public_holidays_as_full_workday=count_half_day_as_full,
            holidays=holidays,
            period_window=period_window,
            reference_date=reference_date,
        )
        if extra_warnings:
            result = result.model_copy(
                update={
                    "period_id": payload.period_id,
                    "warnings": [*result.warnings, *extra_warnings],
                }
            )
        return result
