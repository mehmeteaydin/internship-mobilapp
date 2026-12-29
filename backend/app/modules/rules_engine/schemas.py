from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

EligibilityStatus = Literal["ELIGIBLE", "NOT_ELIGIBLE", "REVIEW_REQUIRED", "CONDITIONAL_ELIGIBLE"]
OverrideStatus = Literal["ELIGIBLE", "NOT_ELIGIBLE", "REVIEW_REQUIRED"]
ProfileScope = Literal["ALL", "ISG1", "ISG2"]
PeriodType = Literal["SEM", "SUM"]
CourseTerm = Literal["FALL", "SPRING"]
CourseType = Literal["ISG1", "ISG2"]
RuleStatus = Literal["DRAFT", "PUBLISHED", "ARCHIVED"]
GradeCategory = Literal[
    "PASSED",
    "FAILED",
    "AMBIGUOUS",
    "EXEMPT_REVIEW",
    "IN_PROGRESS",
    "NOT_TAKEN",
]
ActiveProfile = Literal[
    "ISG2",
    "ISG1",
    "CONDITIONAL_ISG2",
    "CONDITIONAL_ISG1",
    "REVIEW_REQUIRED",
    "NONE",
]


class PeriodOverride(BaseModel):
    override_id: str = Field(min_length=2, max_length=128)
    profile_scope: ProfileScope
    academic_year_index: int = Field(ge=1, le=8)
    period_type: PeriodType
    status: OverrideStatus
    max_count_info: int | None = Field(default=None, ge=0, le=4)
    reason: str = Field(min_length=3, max_length=500)
    effective_from: date
    effective_until: date | None = None
    source_reference: str = Field(min_length=2, max_length=255)

    @model_validator(mode="after")
    def _validate_constraints(self) -> PeriodOverride:
        if self.academic_year_index == 1 and self.period_type == "SEM" and self.status == "ELIGIBLE":
            raise ValueError(
                "1. sınıf Sömestr (Y1_SEM) mutlak yasağı MVP'de override ile ELIGIBLE yapılamaz."
            )
        if self.effective_until is not None and self.effective_until < self.effective_from:
            raise ValueError("Bitiş tarihi başlangıç tarihinden önce olamaz.")
        return self


class GlobalToggles(BaseModel):
    isg1_validity_academic_years: int = Field(ge=1, le=4)
    exclude_public_holidays: bool
    allow_saturday_workday: bool
    count_half_day_public_holidays_as_full_workday: bool


class RuleLimits(BaseModel):
    semester_max_count: int = Field(ge=0, le=2)
    summer_max_count: int = Field(ge=1, le=3)
    first_year_semester_allowed: bool
    first_year_summer_max_count: int = Field(ge=0, le=2)

    @model_validator(mode="after")
    def _validate_y1_sem(self) -> RuleLimits:
        if self.first_year_semester_allowed:
            raise ValueError("1. sınıf Sömestr (Y1_SEM) staj yasağı MVP'de değiştirilemez.")
        return self


class Isg1Policy(BaseModel):
    validity_years: int = Field(ge=1, le=4)
    fall_pass_start: Literal["same_academic_year_semester"] = "same_academic_year_semester"
    spring_pass_start: Literal["same_academic_year_summer"] = "same_academic_year_summer"
    validity_end: Literal["end_of_following_academic_year_summer"] = (
        "end_of_following_academic_year_summer"
    )


class Isg2Policy(BaseModel):
    validity: Literal["unlimited"] = "unlimited"
    start: Literal["first_eligible_internship_period_after_passed_term"] = (
        "first_eligible_internship_period_after_passed_term"
    )
    retroactive: Literal[False] = False


def _ranges_overlap(
    a_start: date,
    a_end: date | None,
    b_start: date,
    b_end: date | None,
) -> bool:
    eff_a_end = a_end or date.max
    eff_b_end = b_end or date.max
    return a_start <= eff_b_end and b_start <= eff_a_end


class RuleConfigV31(BaseModel):
    schema_version: Literal["3.1"] = "3.1"
    title: str = Field(min_length=3, max_length=255)
    global_toggles: GlobalToggles
    limits: RuleLimits
    isg1_policy: Isg1Policy
    isg2_policy: Isg2Policy
    period_overrides: list[PeriodOverride] = Field(default_factory=list)
    undefined_period_policy: Literal["NOT_ELIGIBLE"] = "NOT_ELIGIBLE"
    review_status: Literal["REVIEW_REQUIRED"] = "REVIEW_REQUIRED"

    @model_validator(mode="after")
    def _validate_overrides(self) -> RuleConfigV31:
        seen_ids: set[str] = set()
        for idx, current in enumerate(self.period_overrides):
            if current.override_id in seen_ids:
                raise ValueError(f"Yinelenen override_id: {current.override_id}")
            seen_ids.add(current.override_id)

            for other in self.period_overrides[idx + 1 :]:
                if (
                    current.profile_scope == other.profile_scope
                    and current.academic_year_index == other.academic_year_index
                    and current.period_type == other.period_type
                    and _ranges_overlap(
                        current.effective_from,
                        current.effective_until,
                        other.effective_from,
                        other.effective_until,
                    )
                ):
                    raise ValueError(
                        f"Çakışan period_override: {other.profile_scope} "
                        f"Y{other.academic_year_index}_{other.period_type} tarih aralığı "
                        f"{current.override_id} ile çakışıyor."
                    )
        return self


class CourseRecordInput(BaseModel):
    grade: str | None = None
    passed_academic_year_index: int | None = Field(default=None, ge=1, le=10)
    passed_term: CourseTerm | None = None
    retake_note: str | None = None


class StudentEligibilityInput(BaseModel):
    current_class_year: int = Field(default=1, ge=1, le=10)
    isg1: CourseRecordInput | None = None
    isg2: CourseRecordInput | None = None
    assume_in_progress_passed: bool = False
    only_internship_remaining: bool = False
    target_periods: list[str] | None = None
    evaluation_date: date | None = None
    exclude_past_periods: bool = False
    closed_period_ids: list[str] = Field(default_factory=list)


class PeriodEvaluation(BaseModel):
    period_id: str
    academic_year_index: int | None
    period_type: PeriodType | None
    status: EligibilityStatus
    max_count_info: int
    reason: str
    overridden_by: str | None = None


class EligibilityEvaluationResult(BaseModel):
    overall_status: EligibilityStatus
    active_profile: ActiveProfile
    eligible_period_ids: list[str]
    periods: list[PeriodEvaluation]
    assumptions: list[str]
    warnings: list[str]
    informational_limits_note: str


class AffectedPeriodDiff(BaseModel):
    period: str
    before: EligibilityStatus
    after: EligibilityStatus


class SimulateProfileDiff(BaseModel):
    profile_id: str
    profile_label: str
    before_status: EligibilityStatus
    after_status: EligibilityStatus
    changed: bool
    affected_periods: list[AffectedPeriodDiff]


class SimulateDiffSummary(BaseModel):
    total_profiles: int
    changed_profiles: int
    unchanged_profiles: int


class SimulateDiffResponse(BaseModel):
    draft_rule_set_id: str
    baseline_rule_set_id: str
    summary: SimulateDiffSummary
    profile_diffs: list[SimulateProfileDiff]


class FlowchartNode(BaseModel):
    id: str
    position: dict[str, float]
    data: dict[str, Any]
    style: dict[str, Any]


class FlowchartEdge(BaseModel):
    id: str
    source: str
    target: str
    label: str | None = None
    animated: bool = False


class FlowchartResponse(BaseModel):
    rule_set_id: str | None = None
    version_tag: str | None = None
    nodes: list[FlowchartNode]
    edges: list[FlowchartEdge]
    mermaid: str


class RuleSetRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version_tag: str
    academic_year: str
    status: RuleStatus
    lock_version: int
    effective_from: date
    effective_until: date | None = None
    created_by: str
    approved_by: str | None = None
    created_at: datetime
    config_json: RuleConfigV31


class MatrixPeriodSummary(BaseModel):
    period_id: str
    status: EligibilityStatus
    max_count_info: int
    reason: str
    overridden_by: str | None = None


class StandardMatrixRow(BaseModel):
    profile_id: str
    profile_label: str
    overall_status: EligibilityStatus
    periods: list[MatrixPeriodSummary]


class ActiveRuleSetResponse(RuleSetRecordResponse):
    standard_matrix: list[StandardMatrixRow]


class RuleSetCreateRequest(BaseModel):
    source_id: str | None = None
    version_tag: str = Field(min_length=2, max_length=64)
    academic_year: str | None = Field(default=None, min_length=4, max_length=32)
    effective_from: date | None = None
    effective_until: date | None = None
    config_json: RuleConfigV31 | None = None


class RuleSetDraftPatchRequest(BaseModel):
    config_json: RuleConfigV31
    lock_version: int = Field(ge=1)
    academic_year: str | None = Field(default=None, min_length=4, max_length=32)
    effective_from: date | None = None
    effective_until: date | None = None


class RuleSetPublishRequest(BaseModel):
    approved_by: str = Field(min_length=2, max_length=255)
    lock_version: int | None = Field(default=None, ge=1)


class CourseAliasCreateRequest(BaseModel):
    course_type: CourseType
    course_code: str = Field(min_length=2, max_length=64)
    course_name_alias: str = Field(min_length=2, max_length=255)
    is_active: bool = True


class CourseAliasPatchRequest(BaseModel):
    course_type: CourseType | None = None
    course_code: str | None = Field(default=None, min_length=2, max_length=64)
    course_name_alias: str | None = Field(default=None, min_length=2, max_length=255)
    is_active: bool | None = None


class CourseAliasResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    course_type: CourseType
    course_code: str
    course_name_alias: str
    is_active: bool
    updated_by: str
    updated_at: datetime
