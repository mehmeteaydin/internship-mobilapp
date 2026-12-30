from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from app.modules.rules_engine.evaluator import evaluate_eligibility, istanbul_today
from app.modules.rules_engine.schemas import (
    AffectedPeriodDiff,
    CourseRecordInput,
    RuleConfigV31,
    SimulateDiffResponse,
    SimulateDiffSummary,
    SimulateProfileDiff,
    StudentEligibilityInput,
)

STANDARD_PERIODS = [
    "Y1_SEM",
    "Y1_SUM",
    "Y2_SEM",
    "Y2_SUM",
    "Y3_SEM",
    "Y3_SUM",
    "Y4_SEM",
    "Y4_SUM",
    "Y5_SEM",
    "Y5_SUM",
]


@dataclass(frozen=True, slots=True)
class StandardSimulationProfile:
    profile_id: str
    profile_label: str
    student_input: StudentEligibilityInput


STANDARD_SIMULATION_PROFILES: tuple[StandardSimulationProfile, ...] = (
    StandardSimulationProfile(
        profile_id="P1_NO_ISG",
        profile_label="İSG Hiç Geçilmemiş",
        student_input=StudentEligibilityInput(current_class_year=1),
    ),
    StandardSimulationProfile(
        profile_id="P2_ISG1_Y1_FALL",
        profile_label="1. Sınıf Güz İSG 1 Geçti",
        student_input=StudentEligibilityInput(
            current_class_year=1,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=1, passed_term="FALL"),
        ),
    ),
    StandardSimulationProfile(
        profile_id="P3_ISG1_Y1_SPRING",
        profile_label="1. Sınıf Bahar İSG 1 Geçti",
        student_input=StudentEligibilityInput(
            current_class_year=1,
            isg1=CourseRecordInput(grade="CC", passed_academic_year_index=1, passed_term="SPRING"),
        ),
    ),
    StandardSimulationProfile(
        profile_id="P4_ISG1_Y2_FALL",
        profile_label="2. Sınıf Güz İSG 1 Geçti",
        student_input=StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="BB", passed_academic_year_index=2, passed_term="FALL"),
        ),
    ),
    StandardSimulationProfile(
        profile_id="P5_ISG1_Y4_SPRING",
        profile_label="4. Sınıf Bahar İSG 1 Geçti (5. Yıl Dinamik)",
        student_input=StudentEligibilityInput(
            current_class_year=4,
            isg1=CourseRecordInput(grade="BA", passed_academic_year_index=4, passed_term="SPRING"),
        ),
    ),
    StandardSimulationProfile(
        profile_id="P6_ISG2_Y3_SPRING",
        profile_label="3. Sınıf Bahar İSG 2 Geçti",
        student_input=StudentEligibilityInput(
            current_class_year=3,
            isg2=CourseRecordInput(grade="AA", passed_academic_year_index=3, passed_term="SPRING"),
        ),
    ),
    StandardSimulationProfile(
        profile_id="P7_ISG1_DC_ONLY",
        profile_label="Yalnızca İSG 1 DC/DD",
        student_input=StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="DC", passed_academic_year_index=1, passed_term="FALL"),
        ),
    ),
    StandardSimulationProfile(
        profile_id="P8_ISG2_MU",
        profile_label="İSG 2 Muaf (MU)",
        student_input=StudentEligibilityInput(
            current_class_year=3,
            isg2=CourseRecordInput(grade="MU"),
        ),
    ),
    StandardSimulationProfile(
        profile_id="P9_ISG1_IN_PROGRESS",
        profile_label="İSG 1 Devam Ediyor (Simülasyon)",
        student_input=StudentEligibilityInput(
            current_class_year=1,
            isg1=CourseRecordInput(
                grade="Devam Ediyor",
                passed_academic_year_index=1,
                passed_term="FALL",
            ),
            assume_in_progress_passed=True,
        ),
    ),
)


def simulate_config_diff(
    *,
    baseline_config: RuleConfigV31,
    draft_config: RuleConfigV31,
    baseline_rule_set_id: str,
    draft_rule_set_id: str,
    evaluation_date: date | None = None,
) -> SimulateDiffResponse:
    """Compare baseline vs draft rule configs across all standard student profiles."""
    eval_date = evaluation_date or istanbul_today()
    diffs: list[SimulateProfileDiff] = []

    for profile in STANDARD_SIMULATION_PROFILES:
        student_input = profile.student_input.model_copy(
            update={"target_periods": STANDARD_PERIODS, "evaluation_date": eval_date}
        )
        before_res = evaluate_eligibility(baseline_config, student_input)
        after_res = evaluate_eligibility(draft_config, student_input)

        affected: list[AffectedPeriodDiff] = []
        for before_p, after_p in zip(before_res.periods, after_res.periods):
            if before_p.status != after_p.status:
                affected.append(
                    AffectedPeriodDiff(
                        period=before_p.period_id,
                        before=before_p.status,
                        after=after_p.status,
                    )
                )

        before_status = affected[0].before if affected else before_res.overall_status
        after_status = affected[0].after if affected else after_res.overall_status
        diffs.append(
            SimulateProfileDiff(
                profile_id=profile.profile_id,
                profile_label=profile.profile_label,
                before_status=before_status,
                after_status=after_status,
                changed=bool(affected),
                affected_periods=affected,
            )
        )

    changed_profiles = sum(1 for d in diffs if d.changed)
    return SimulateDiffResponse(
        draft_rule_set_id=draft_rule_set_id,
        baseline_rule_set_id=baseline_rule_set_id,
        summary=SimulateDiffSummary(
            total_profiles=len(diffs),
            changed_profiles=changed_profiles,
            unchanged_profiles=len(diffs) - changed_profiles,
        ),
        profile_diffs=diffs,
    )
