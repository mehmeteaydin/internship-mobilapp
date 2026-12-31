from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.modules.rules_engine.schemas import (
    ActiveProfile,
    CourseTerm,
    CourseType,
    EligibilityStatus,
    PeriodEvaluation,
)

_TARGET_PERIOD_RE = re.compile(r"^Y([1-9]|10)_(SEM|SUM)$")

ConfidenceLevel = Literal["HIGH", "MEDIUM", "LOW"]
TranscriptSourceFormat = Literal["E_DEVLET", "OBS", "UNKNOWN"]


class CourseAliasMatch(BaseModel):
    course_type: CourseType
    course_code: str
    course_name_alias: str = ""


class CourseSnapshot(BaseModel):
    detected: bool = False
    course_code: str | None = None
    course_name: str | None = None
    grade: str | None = None
    passed_academic_year_index: int | None = Field(default=None, ge=1, le=10)
    passed_term: CourseTerm | None = None
    term_label: str | None = None
    confidence: ConfidenceLevel = "LOW"
    retake_detected: bool = False
    retake_note: str | None = None


class TranscriptSnapshot(BaseModel):
    current_class_year: int = Field(default=1, ge=1, le=10)
    class_year_confidence: ConfidenceLevel = "LOW"
    isg1: CourseSnapshot = Field(default_factory=CourseSnapshot)
    isg2: CourseSnapshot = Field(default_factory=CourseSnapshot)
    only_internship_remaining: bool = False


class TranscriptAnalyzeResponse(BaseModel):
    source_format: TranscriptSourceFormat
    parser_snapshot: TranscriptSnapshot
    analysis_hash: str
    transcript_analysis_token: str
    token_expires_in_seconds: int
    requires_student_confirmation: bool = True
    low_confidence_fields: list[str]
    warnings: list[str]


class EligibilityEvaluateRequest(BaseModel):
    parser_snapshot: TranscriptSnapshot
    confirmed_snapshot: TranscriptSnapshot
    transcript_analysis_token: str = Field(min_length=10)
    student_confirmed: bool
    assume_in_progress_passed: bool = False
    target_periods: list[str] | None = Field(default=None, max_length=20)

    @field_validator("target_periods")
    @classmethod
    def _validate_target_periods(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        for item in value:
            if not _TARGET_PERIOD_RE.match(item):
                raise ValueError(
                    f"Geçersiz dönem formatı: '{item}'. Beklenen biçim: Y1_SEM .. Y10_SUM."
                )
        return value


class EligibilityEvaluateResponse(BaseModel):
    rule_set_id: str
    rule_version: str
    overall_status: EligibilityStatus
    active_profile: ActiveProfile
    student_confirmed: bool
    student_declared: bool
    modified_fields: list[str]
    declaration_badge: str | None = None
    document_authorized: bool
    document_authorization_token: str | None = None
    document_token_expires_in_seconds: int | None = None
    eligible_period_ids: list[str]
    # Subset of eligible periods an official form can be issued for right now.
    document_period_ids: list[str] = Field(default_factory=list)
    periods: list[PeriodEvaluation]
    assumptions: list[str]
    warnings: list[str]
    informational_limits_note: str
    commission_guidance: str | None = None
