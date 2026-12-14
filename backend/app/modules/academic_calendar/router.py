from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.academic_calendar.schemas import (
    AcademicPeriodCreateRequest,
    AcademicPeriodPatchRequest,
    AcademicPeriodResponse,
    CalculateDatesRequest,
    CalculateDatesResponse,
    CalendarDayCreateRequest,
    CalendarDayPatchRequest,
    CalendarDayResponse,
)
from app.modules.academic_calendar.service import AcademicCalendarService
from app.modules.admin_auth.dependencies import get_current_admin
from app.modules.admin_auth.models import AdminUser

admin_periods_router = APIRouter(
    prefix="/api/v1/admin/academic-periods",
    tags=["admin-academic-periods"],
)
admin_days_router = APIRouter(
    prefix="/api/v1/admin/calendar-days",
    tags=["admin-calendar-days"],
)
public_docs_dates_router = APIRouter(
    prefix="/api/v1/documents",
    tags=["documents"],
)
public_calendar_router = APIRouter(
    prefix="/api/v1",
    tags=["academic-calendar"],
)

router = APIRouter()


@admin_periods_router.get("", response_model=list[AcademicPeriodResponse])
async def list_academic_periods(
    academic_year: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> list[AcademicPeriodResponse]:
    service = AcademicCalendarService(db)
    items = await service.list_periods(academic_year=academic_year)
    return [AcademicPeriodResponse.model_validate(item) for item in items]


@admin_periods_router.post(
    "",
    response_model=AcademicPeriodResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_academic_period(
    payload: AcademicPeriodCreateRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> AcademicPeriodResponse:
    service = AcademicCalendarService(db)
    created = await service.create_period(payload, admin_id=admin.email)
    return AcademicPeriodResponse.model_validate(created)


@admin_periods_router.get("/{period_id}", response_model=AcademicPeriodResponse)
async def get_academic_period_detail(
    period_id: str,
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> AcademicPeriodResponse:
    service = AcademicCalendarService(db)
    item = await service.get_period_or_404(period_id)
    return AcademicPeriodResponse.model_validate(item)


@admin_periods_router.patch("/{period_id}", response_model=AcademicPeriodResponse)
async def update_academic_period(
    period_id: str,
    payload: AcademicPeriodPatchRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> AcademicPeriodResponse:
    service = AcademicCalendarService(db)
    updated = await service.update_period(period_id, payload, admin_id=admin.email)
    return AcademicPeriodResponse.model_validate(updated)


@admin_periods_router.delete("/{period_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_academic_period(
    period_id: str,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> Response:
    service = AcademicCalendarService(db)
    await service.delete_period(period_id, admin_id=admin.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@admin_days_router.get("", response_model=list[CalendarDayResponse])
async def list_calendar_days(
    year: int | None = Query(default=None, ge=2000, le=2100),
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> list[CalendarDayResponse]:
    service = AcademicCalendarService(db)
    items = await service.list_calendar_days(year=year)
    return [CalendarDayResponse.model_validate(item) for item in items]


@admin_days_router.post(
    "",
    response_model=CalendarDayResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_calendar_day(
    payload: CalendarDayCreateRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> CalendarDayResponse:
    service = AcademicCalendarService(db)
    created = await service.create_calendar_day(payload, admin_id=admin.email)
    return CalendarDayResponse.model_validate(created)


@admin_days_router.get("/{day_id}", response_model=CalendarDayResponse)
async def get_calendar_day_detail(
    day_id: str,
    db: AsyncSession = Depends(get_db),
    _: AdminUser = Depends(get_current_admin),
) -> CalendarDayResponse:
    service = AcademicCalendarService(db)
    item = await service.get_calendar_day_or_404(day_id)
    return CalendarDayResponse.model_validate(item)


@admin_days_router.patch("/{day_id}", response_model=CalendarDayResponse)
async def update_calendar_day(
    day_id: str,
    payload: CalendarDayPatchRequest,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> CalendarDayResponse:
    service = AcademicCalendarService(db)
    updated = await service.update_calendar_day(day_id, payload, admin_id=admin.email)
    return CalendarDayResponse.model_validate(updated)


@admin_days_router.delete("/{day_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_calendar_day(
    day_id: str,
    db: AsyncSession = Depends(get_db),
    admin: AdminUser = Depends(get_current_admin),
) -> Response:
    service = AcademicCalendarService(db)
    await service.delete_calendar_day(day_id, admin_id=admin.email)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@public_calendar_router.get(
    "/academic-periods",
    response_model=list[AcademicPeriodResponse],
)
async def list_public_academic_periods(
    academic_year: str | None = None,
    db: AsyncSession = Depends(get_db),
) -> list[AcademicPeriodResponse]:
    """Return active academic periods for student/mobile clients without admin auth."""
    service = AcademicCalendarService(db)
    items = await service.list_periods(academic_year=academic_year)
    return [AcademicPeriodResponse.model_validate(item) for item in items]


@public_calendar_router.get(
    "/calendar-days",
    response_model=list[CalendarDayResponse],
)
async def list_public_calendar_days(
    year: int | None = Query(default=None, ge=2000, le=2100),
    db: AsyncSession = Depends(get_db),
) -> list[CalendarDayResponse]:
    """Return configured holiday/calendar days for student/mobile clients without admin auth."""
    service = AcademicCalendarService(db)
    items = await service.list_calendar_days(year=year)
    return [CalendarDayResponse.model_validate(item) for item in items]


@public_docs_dates_router.post("/calculate-dates", response_model=CalculateDatesResponse)
async def calculate_internship_dates_endpoint(
    payload: CalculateDatesRequest,
    db: AsyncSession = Depends(get_db),
) -> CalculateDatesResponse:
    service = AcademicCalendarService(db)
    return await service.calculate_dates(payload)


router.include_router(admin_periods_router)
router.include_router(admin_days_router)
router.include_router(public_calendar_router)
router.include_router(public_docs_dates_router)
