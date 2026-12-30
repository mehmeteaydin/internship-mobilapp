from __future__ import annotations

from datetime import date

import pytest

from app.modules.rules_engine.evaluator import classify_grade, evaluate_eligibility
from app.modules.rules_engine.schemas import (
    CourseRecordInput,
    GlobalToggles,
    Isg1Policy,
    Isg2Policy,
    PeriodOverride,
    RuleConfigV31,
    RuleLimits,
    StudentEligibilityInput,
)
from app.modules.rules_engine.simulator import simulate_config_diff

EVAL_DATE = date(2026, 11, 28)


def _base_config(*, overrides: list[PeriodOverride] | None = None) -> RuleConfigV31:
    return RuleConfigV31(
        schema_version="3.1",
        title="Staj Uygunluk Kuralları",
        global_toggles=GlobalToggles(
            isg1_validity_academic_years=2,
            exclude_public_holidays=True,
            allow_saturday_workday=False,
            count_half_day_public_holidays_as_full_workday=True,
        ),
        limits=RuleLimits(
            semester_max_count=1,
            summer_max_count=2,
            first_year_semester_allowed=False,
            first_year_summer_max_count=1,
        ),
        isg1_policy=Isg1Policy(validity_years=2),
        isg2_policy=Isg2Policy(),
        period_overrides=overrides or [],
    )


def _status_map(result) -> dict[str, str]:
    return {p.period_id: p.status for p in result.periods}


def _period_map(result) -> dict[str, object]:
    return {p.period_id: p for p in result.periods}


def test_s01_no_isg_passed_all_periods_not_eligible() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="FF"),
            isg2=None,
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res.overall_status == "NOT_ELIGIBLE"
    assert res.active_profile == "NONE"
    assert res.eligible_period_ids == []
    assert all(p.status == "NOT_ELIGIBLE" and p.max_count_info == 0 for p in res.periods)


def test_s02_definite_eligibility_not_blocked_by_other_course_dc_dd() -> None:
    cfg = _base_config()

    # Case A: ISG 2 PASSED + ISG 1 DC -> ISG 2 keeps eligibility
    res_isg2 = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=3,
            isg1=CourseRecordInput(grade="DC", passed_academic_year_index=1, passed_term="FALL"),
            isg2=CourseRecordInput(grade="CC", passed_academic_year_index=3, passed_term="SPRING"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res_isg2.overall_status == "ELIGIBLE"
    assert res_isg2.active_profile == "ISG2"
    assert "Y3_SUM" in res_isg2.eligible_period_ids
    assert "Y5_SUM" in res_isg2.eligible_period_ids

    # Case B: ISG 1 PASSED + ISG 2 DD -> ISG 1 window remains ELIGIBLE
    res_isg1 = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="BB", passed_academic_year_index=2, passed_term="FALL"),
            isg2=CourseRecordInput(grade="DD", passed_academic_year_index=3, passed_term="SPRING"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res_isg1.overall_status == "ELIGIBLE"
    assert res_isg1.active_profile == "ISG1"
    assert set(res_isg1.eligible_period_ids) == {"Y2_SEM", "Y2_SUM", "Y3_SEM", "Y3_SUM"}


def test_s03_isg1_year1_fall_periods_and_limits() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=1,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=1, passed_term="FALL"),
            evaluation_date=EVAL_DATE,
        ),
    )
    pmap = _period_map(res)
    assert res.overall_status == "ELIGIBLE"
    assert pmap["Y1_SEM"].status == "NOT_ELIGIBLE"
    assert pmap["Y1_SEM"].max_count_info == 0
    assert pmap["Y1_SUM"].status == "ELIGIBLE" and pmap["Y1_SUM"].max_count_info == 1
    assert pmap["Y2_SEM"].status == "ELIGIBLE" and pmap["Y2_SEM"].max_count_info == 1
    assert pmap["Y2_SUM"].status == "ELIGIBLE" and pmap["Y2_SUM"].max_count_info == 2
    assert pmap["Y3_SEM"].status == "NOT_ELIGIBLE"
    assert pmap["Y3_SUM"].status == "NOT_ELIGIBLE"


def test_s04_isg1_spring_pass_starts_same_year_summer() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="CB", passed_academic_year_index=2, passed_term="SPRING"),
            evaluation_date=EVAL_DATE,
        ),
    )
    smap = _status_map(res)
    assert smap["Y2_SEM"] == "NOT_ELIGIBLE"
    assert smap["Y2_SUM"] == "ELIGIBLE"
    assert smap["Y3_SEM"] == "ELIGIBLE"
    assert smap["Y3_SUM"] == "ELIGIBLE"
    assert smap["Y4_SEM"] == "NOT_ELIGIBLE"


@pytest.mark.parametrize(
    ("year", "term", "expected_eligible"),
    [
        (2, "FALL", {"Y2_SEM", "Y2_SUM", "Y3_SEM", "Y3_SUM"}),
        (2, "SPRING", {"Y2_SUM", "Y3_SEM", "Y3_SUM"}),
        (3, "FALL", {"Y3_SEM", "Y3_SUM", "Y4_SEM", "Y4_SUM"}),
        (3, "SPRING", {"Y3_SUM", "Y4_SEM", "Y4_SUM"}),
        (4, "FALL", {"Y4_SEM", "Y4_SUM", "Y5_SEM", "Y5_SUM"}),
        (4, "SPRING", {"Y4_SUM", "Y5_SEM", "Y5_SUM"}),
    ],
)
def test_s05_isg1_years_2_3_4_dynamic_window(year: int, term: str, expected_eligible: set[str]) -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=year,
            isg1=CourseRecordInput(grade="BA", passed_academic_year_index=year, passed_term=term),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert set(res.eligible_period_ids) == expected_eligible


def test_s06_isg1_year4_generates_year5_dynamically() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=4,
            isg1=CourseRecordInput(grade="CC", passed_academic_year_index=4, passed_term="FALL"),
            evaluation_date=EVAL_DATE,
        ),
    )
    smap = _status_map(res)
    assert "Y5_SEM" in smap and smap["Y5_SEM"] == "ELIGIBLE"
    assert "Y5_SUM" in smap and smap["Y5_SUM"] == "ELIGIBLE"


def test_s07_isg2_year3_spring_unlimited_non_retroactive() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=3,
            isg2=CourseRecordInput(grade="AA", passed_academic_year_index=3, passed_term="SPRING"),
            evaluation_date=EVAL_DATE,
        ),
    )
    smap = _status_map(res)
    for closed in ("Y1_SEM", "Y1_SUM", "Y2_SEM", "Y2_SUM", "Y3_SEM"):
        assert smap[closed] == "NOT_ELIGIBLE"
    for open_p in ("Y3_SUM", "Y4_SEM", "Y4_SUM", "Y5_SEM", "Y5_SUM"):
        assert smap[open_p] == "ELIGIBLE"

    # Also verify arbitrary future years (e.g. Y7_SUM) remain ELIGIBLE
    future_res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=3,
            isg2=CourseRecordInput(grade="AA", passed_academic_year_index=3, passed_term="SPRING"),
            target_periods=["Y7_SEM", "Y7_SUM"],
            evaluation_date=EVAL_DATE,
        ),
    )
    assert future_res.eligible_period_ids == ["Y7_SEM", "Y7_SUM"]


def test_s08_isg2_takes_priority_over_isg1() -> None:
    cfg = _base_config()
    # ISG 1 passed in Y1 Fall (normally expired by Y3), but ISG 2 passed in Y3 Spring -> ISG 2 wins
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=4,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=1, passed_term="FALL"),
            isg2=CourseRecordInput(grade="BB", passed_academic_year_index=3, passed_term="SPRING"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res.active_profile == "ISG2"
    smap = _status_map(res)
    assert smap["Y4_SUM"] == "ELIGIBLE"
    assert smap["Y5_SUM"] == "ELIGIBLE"
    # Non-retroactive under ISG 2 priority
    assert smap["Y1_SUM"] == "NOT_ELIGIBLE"


def test_s09_only_dc_or_dd_returns_review_required() -> None:
    cfg = _base_config()
    for grade in ("DC", "DD"):
        res = evaluate_eligibility(
            cfg,
            StudentEligibilityInput(
                current_class_year=2,
                isg1=CourseRecordInput(grade=grade, passed_academic_year_index=1, passed_term="FALL"),
                evaluation_date=EVAL_DATE,
            ),
        )
        assert res.overall_status == "REVIEW_REQUIRED"
        assert res.active_profile == "REVIEW_REQUIRED"
        assert res.eligible_period_ids == []
        smap = _status_map(res)
        assert smap["Y1_SEM"] == "NOT_ELIGIBLE"
        assert smap["Y2_SUM"] == "REVIEW_REQUIRED"


def test_s10_isg1_mu_unknown_year_returns_review_required() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="MU"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res.overall_status == "REVIEW_REQUIRED"
    assert res.eligible_period_ids == []


def test_s11_isg2_mu_returns_review_required() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=3,
            isg2=CourseRecordInput(grade="MU", passed_academic_year_index=3, passed_term="SPRING"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res.overall_status == "REVIEW_REQUIRED"
    assert res.eligible_period_ids == []


def test_s12_in_progress_with_assumption_returns_conditional_eligible() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=1,
            isg1=CourseRecordInput(
                grade="Devam Ediyor",
                passed_academic_year_index=1,
                passed_term="FALL",
            ),
            assume_in_progress_passed=True,
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res.overall_status == "CONDITIONAL_ELIGIBLE"
    assert res.active_profile == "CONDITIONAL_ISG1"
    assert res.eligible_period_ids == []  # No official document authorization
    assert res.assumptions
    smap = _status_map(res)
    assert smap["Y1_SEM"] == "NOT_ELIGIBLE"
    assert smap["Y1_SUM"] == "CONDITIONAL_ELIGIBLE"
    assert smap["Y2_SUM"] == "CONDITIONAL_ELIGIBLE"


def test_s13_undefined_period_rejected_by_default() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=3,
            isg2=CourseRecordInput(grade="AA", passed_academic_year_index=3, passed_term="SPRING"),
            target_periods=["Y3_SUM", "WINTER_2027", "Y0_SEM"],
            evaluation_date=EVAL_DATE,
        ),
    )
    smap = _status_map(res)
    assert smap["Y3_SUM"] == "ELIGIBLE"
    assert smap["WINTER_2027"] == "NOT_ELIGIBLE"
    assert smap["Y0_SEM"] == "NOT_ELIGIBLE"
    assert res.eligible_period_ids == ["Y3_SUM"]


def test_s14_y1_sem_prohibition_overrides_general_opening_even_on_isg2_y1_fall() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=1,
            isg2=CourseRecordInput(grade="AA", passed_academic_year_index=1, passed_term="FALL"),
            evaluation_date=EVAL_DATE,
        ),
    )
    smap = _status_map(res)
    assert smap["Y1_SEM"] == "NOT_ELIGIBLE"
    assert smap["Y1_SUM"] == "ELIGIBLE"


def test_s15_limits_are_informational_only_no_past_internship_tracking() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=1, passed_term="FALL"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert "daha önce tamamladığınız stajlar" in res.informational_limits_note
    pmap = _period_map(res)
    assert pmap["Y1_SUM"].max_count_info == 1
    assert pmap["Y2_SUM"].max_count_info == 2


def test_s16_period_overrides_empty_valid_effective_dates_and_hard_constraints() -> None:
    # 1) Empty overrides
    empty_cfg = _base_config(overrides=[])
    res_empty = evaluate_eligibility(
        empty_cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=2, passed_term="FALL"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert _status_map(res_empty)["Y2_SUM"] == "ELIGIBLE"

    # 2) Valid override within active date window
    ov = PeriodOverride(
        override_id="committee-2026-001",
        profile_scope="ISG1",
        academic_year_index=2,
        period_type="SUM",
        status="REVIEW_REQUIRED",
        max_count_info=2,
        reason="Komisyon özel incelemesi",
        effective_from=date(2026, 11, 24),
        effective_until=date(2026, 12, 31),
        source_reference="Komisyon Kararı 2026/01",
    )
    ov_cfg = _base_config(overrides=[ov])
    res_active = evaluate_eligibility(
        ov_cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=2, passed_term="FALL"),
            evaluation_date=date(2026, 12, 1),
        ),
    )
    pmap = _period_map(res_active)
    assert pmap["Y2_SUM"].status == "REVIEW_REQUIRED"
    assert pmap["Y2_SUM"].overridden_by == "committee-2026-001"
    assert "Y2_SUM" not in res_active.eligible_period_ids

    # Outside effective date window -> override does not apply
    res_expired = evaluate_eligibility(
        ov_cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=2, passed_term="FALL"),
            evaluation_date=date(2027, 1, 5),
        ),
    )
    assert _status_map(res_expired)["Y2_SUM"] == "ELIGIBLE"

    # 3) Hard constraint: NO_ISG cannot become ELIGIBLE even with an override
    all_open_ov = PeriodOverride(
        override_id="force-open-y2",
        profile_scope="ALL",
        academic_year_index=2,
        period_type="SUM",
        status="ELIGIBLE",
        reason="Test override",
        effective_from=date(2026, 1, 1),
        effective_until=None,
        source_reference="Test Ref",
    )
    no_isg_res = evaluate_eligibility(
        _base_config(overrides=[all_open_ov]),
        StudentEligibilityInput(current_class_year=2, evaluation_date=EVAL_DATE),
    )
    assert no_isg_res.overall_status == "NOT_ELIGIBLE"
    assert no_isg_res.eligible_period_ids == []


def test_s17_profile_specific_override_beats_all_override() -> None:
    ov_all = PeriodOverride(
        override_id="all-review",
        profile_scope="ALL",
        academic_year_index=3,
        period_type="SUM",
        status="REVIEW_REQUIRED",
        reason="Genel inceleme",
        effective_from=date(2026, 11, 1),
        effective_until=None,
        source_reference="Karar 1",
    )
    ov_isg2 = PeriodOverride(
        override_id="isg2-eligible",
        profile_scope="ISG2",
        academic_year_index=3,
        period_type="SUM",
        status="ELIGIBLE",
        max_count_info=2,
        reason="İSG 2 için açık",
        effective_from=date(2026, 11, 1),
        effective_until=None,
        source_reference="Karar 2",
    )
    cfg = _base_config(overrides=[ov_all, ov_isg2])

    # ISG 2 profile matches ISG2-specific override (ELIGIBLE), beating ALL (REVIEW_REQUIRED)
    res_isg2 = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=3,
            isg2=CourseRecordInput(grade="AA", passed_academic_year_index=3, passed_term="SPRING"),
            evaluation_date=EVAL_DATE,
        ),
    )
    pmap_isg2 = _period_map(res_isg2)
    assert pmap_isg2["Y3_SUM"].status == "ELIGIBLE"
    assert pmap_isg2["Y3_SUM"].overridden_by == "isg2-eligible"

    # ISG 1 profile falls back to ALL override (REVIEW_REQUIRED)
    res_isg1 = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=3,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=2, passed_term="FALL"),
            evaluation_date=EVAL_DATE,
        ),
    )
    pmap_isg1 = _period_map(res_isg1)
    assert pmap_isg1["Y3_SUM"].status == "REVIEW_REQUIRED"
    assert pmap_isg1["Y3_SUM"].overridden_by == "all-review"


def test_s18_draft_override_change_reflected_in_simulate_diff() -> None:
    baseline = _base_config(
        overrides=[
            PeriodOverride(
                override_id="committee-decision-2026-001",
                profile_scope="ISG1",
                academic_year_index=2,
                period_type="SUM",
                status="REVIEW_REQUIRED",
                max_count_info=2,
                reason="Komisyon incelemesi",
                effective_from=date(2026, 11, 24),
                effective_until=None,
                source_reference="Komisyon Kararı No: 2026/01",
            )
        ]
    )
    draft = _base_config(overrides=[])

    diff = simulate_config_diff(
        baseline_config=baseline,
        draft_config=draft,
        baseline_rule_set_id="rs-base",
        draft_rule_set_id="rs-draft",
        evaluation_date=EVAL_DATE,
    )
    assert diff.summary.total_profiles == 9
    assert diff.summary.changed_profiles >= 2  # P2_ISG1_Y1_FALL, P3_ISG1_Y1_SPRING, P4_ISG1_Y2_FALL
    by_id = {d.profile_id: d for d in diff.profile_diffs}
    assert by_id["P4_ISG1_Y2_FALL"].changed is True
    assert by_id["P4_ISG1_Y2_FALL"].affected_periods[0].period == "Y2_SUM"
    assert by_id["P4_ISG1_Y2_FALL"].affected_periods[0].before == "REVIEW_REQUIRED"
    assert by_id["P4_ISG1_Y2_FALL"].affected_periods[0].after == "ELIGIBLE"
    assert by_id["P1_NO_ISG"].changed is False


def test_grade_g_classified_as_passed_and_turkish_devam_ediyor() -> None:
    assert classify_grade("G") == "PASSED"
    assert classify_grade("devam ediyor") == "IN_PROGRESS"
    assert classify_grade("Devam Ediyor") == "IN_PROGRESS"
    assert classify_grade("DZ") == "FAILED"
    assert classify_grade("GR") == "FAILED"
    assert classify_grade(None) == "NOT_TAKEN"

    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=2,
            isg1=CourseRecordInput(grade="G", passed_academic_year_index=2, passed_term="FALL"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res.overall_status == "ELIGIBLE"


def test_in_progress_without_assumption_stays_not_eligible() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=1,
            isg1=CourseRecordInput(
                grade="Devam Ediyor",
                passed_academic_year_index=1,
                passed_term="FALL",
            ),
            assume_in_progress_passed=False,
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res.overall_status == "NOT_ELIGIBLE"
    assert res.warnings


def test_only_internship_remaining_returns_review_required() -> None:
    cfg = _base_config()
    res = evaluate_eligibility(
        cfg,
        StudentEligibilityInput(
            current_class_year=4,
            only_internship_remaining=True,
            evaluation_date=EVAL_DATE,
        ),
    )
    assert res.overall_status == "REVIEW_REQUIRED"
    assert res.eligible_period_ids == []


def test_defense_in_depth_bypassed_validation_cannot_open_y1_sem_or_no_isg() -> None:
    bypassed_ov = PeriodOverride.model_construct(
        override_id="bypass-y1-sem",
        profile_scope="ALL",
        academic_year_index=1,
        period_type="SEM",
        status="ELIGIBLE",
        max_count_info=1,
        reason="Bypass test",
        effective_from=date(2026, 1, 1),
        effective_until=None,
        source_reference="Bypass",
    )
    bypassed_cfg = _base_config().model_copy(update={"period_overrides": [bypassed_ov]})
    res = evaluate_eligibility(
        bypassed_cfg,
        StudentEligibilityInput(
            current_class_year=1,
            isg1=CourseRecordInput(grade="AA", passed_academic_year_index=1, passed_term="FALL"),
            evaluation_date=EVAL_DATE,
        ),
    )
    assert _status_map(res)["Y1_SEM"] == "NOT_ELIGIBLE"
