from __future__ import annotations

from datetime import date as DateType
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.modules.rules_engine.schemas import PeriodType

DayType = Literal["PUBLIC_HOLIDAY", "RELIGIOUS_HOLIDAY", "UNIVERSITY_ADMIN_HOLIDAY"]
WorkdayMode = Literal[5, 6]


class AcademicPeriodCreateRequest(BaseModel):
    id: str | None = Field(default=None, min_length=2, max_length=64)
    academic_year: str = Field(min_length=4, max_length=32)
    academic_year_index: int = Field(ge=1, le=10)
    period_type: PeriodType
    start_date: DateType
    end_date: DateType
    internship_start_date: DateType
    internship_end_date: DateType

    @model_validator(mode="after")
    def _validate_date_ranges(self) -> AcademicPeriodCreateRequest:
        if self.end_date < self.start_date:
            raise ValueError("Dönem bitiş tarihi başlangıç tarihinden önce olamaz.")
        if self.internship_end_date < self.internship_start_date:
            raise ValueError("Staj bitiş tarihi staj başlangıç tarihinden önce olamaz.")
        return self


class AcademicPeriodPatchRequest(BaseModel):
    academic_year: str | None = Field(default=None, min_length=4, max_length=32)
    academic_year_index: int | None = Field(default=None, ge=1, le=10)
    period_type: PeriodType | None = None
    start_date: DateType | None = None
    end_date: DateType | None = None
    internship_start_date: DateType | None = None
    internship_end_date: DateType | None = None

    @model_validator(mode="after")
    def _validate_partial_ranges(self) -> AcademicPeriodPatchRequest:
        if self.start_date is not None and self.end_date is not None and self.end_date < self.start_date:
            raise ValueError("Dönem bitiş tarihi başlangıç tarihinden önce olamaz.")
        if (
            self.internship_start_date is not None
            and self.internship_end_date is not None
            and self.internship_end_date < self.internship_start_date
        ):
            raise ValueError("Staj bitiş tarihi staj başlangıç tarihinden önce olamaz.")
        return self


class AcademicPeriodResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    academic_year: str
    academic_year_index: int
    period_type: PeriodType
    start_date: DateType
    end_date: DateType
    internship_start_date: DateType
    internship_end_date: DateType


class CalendarDayCreateRequest(BaseModel):
    date: DateType
    name: str = Field(min_length=2, max_length=255)
    day_type: DayType
    is_half_day: bool = False
    is_workday_override: bool = False
    source: str = Field(min_length=2, max_length=255)


class CalendarDayPatchRequest(BaseModel):
    date: DateType | None = None
    name: str | None = Field(default=None, min_length=2, max_length=255)
    day_type: DayType | None = None
    is_half_day: bool | None = None
    is_workday_override: bool | None = None
    source: str | None = Field(default=None, min_length=2, max_length=255)


class CalendarDayResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    date: DateType
    name: str
    day_type: DayType
    is_half_day: bool
    is_workday_override: bool
    source: str


class HolidayImpactItem(BaseModel):
    date: DateType
    name: str
    day_type: DayType
    is_half_day: bool
    counted_as_workday: bool
    note: str


class CalculateDatesRequest(BaseModel):
    start_date: DateType
    target_work_days: int = Field(default=20, ge=1, le=120)
    workday_mode: WorkdayMode = 5
    period_id: str | None = Field(default=None, max_length=64)
    application_date: DateType | None = None


class CalculateDatesResponse(BaseModel):
    start_date: DateType
    effective_start_date: DateType
    end_date: DateType
    target_work_days: int
    counted_work_days: int
    calendar_days_span: int
    workday_mode_requested: WorkdayMode
    saturday_counted: bool
    excluded_holidays: list[HolidayImpactItem]
    half_day_holidays: list[HolidayImpactItem]
    period_id: str | None = None
    outside_official_window: bool = False
    warnings: list[str]
