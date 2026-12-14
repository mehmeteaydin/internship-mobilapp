from __future__ import annotations

from typing import Any

from app.modules.transcript_parser.schemas import CourseSnapshot, TranscriptSnapshot


def normalize_snapshot_for_hash(snapshot: TranscriptSnapshot) -> dict[str, Any]:
    """Return canonical JSON-serializable snapshot dict for SHA-256 hashing."""
    return snapshot.model_dump(mode="json")


def _norm_grade(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = raw.strip().upper()
    return cleaned or None


def _norm_code(raw: str | None) -> str | None:
    if raw is None:
        return None
    cleaned = raw.strip().upper()
    return cleaned or None


def _diff_course(prefix: str, parsed: CourseSnapshot, confirmed: CourseSnapshot) -> list[str]:
    changed: list[str] = []
    if parsed.detected != confirmed.detected:
        changed.append(f"{prefix}.detected")
    if _norm_code(parsed.course_code) != _norm_code(confirmed.course_code):
        changed.append(f"{prefix}.course_code")
    if _norm_grade(parsed.grade) != _norm_grade(confirmed.grade):
        changed.append(f"{prefix}.grade")
    if parsed.passed_academic_year_index != confirmed.passed_academic_year_index:
        changed.append(f"{prefix}.passed_academic_year_index")
    if parsed.passed_term != confirmed.passed_term:
        changed.append(f"{prefix}.passed_term")
    return changed


def compute_snapshot_diff(
    parser_snapshot: TranscriptSnapshot,
    confirmed_snapshot: TranscriptSnapshot,
) -> list[str]:
    """Compute eligibility-relevant differences between parser output and student confirmation.

    Cosmetic/metadata fields (e.g. confidence, retake_note, term_label) are excluded so
    client UI formatting never triggers a false student_declared flag.
    """
    changed: list[str] = []
    if parser_snapshot.current_class_year != confirmed_snapshot.current_class_year:
        changed.append("current_class_year")
    if parser_snapshot.only_internship_remaining != confirmed_snapshot.only_internship_remaining:
        changed.append("only_internship_remaining")

    changed.extend(_diff_course("isg1", parser_snapshot.isg1, confirmed_snapshot.isg1))
    changed.extend(_diff_course("isg2", parser_snapshot.isg2, confirmed_snapshot.isg2))
    return sorted(changed)
