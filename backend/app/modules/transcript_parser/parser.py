from __future__ import annotations

import io
import re
from dataclasses import dataclass

import pymupdf

from app.core.errors import ApiError
from app.modules.rules_engine.evaluator import classify_grade
from app.modules.rules_engine.schemas import CourseTerm, CourseType
from app.modules.transcript_parser.schemas import (
    ConfidenceLevel,
    CourseAliasMatch,
    CourseSnapshot,
    TranscriptSnapshot,
    TranscriptSourceFormat,
)

DEFAULT_MAX_UPLOAD_BYTES = 5_242_880

_DEFAULT_ALIASES: tuple[CourseAliasMatch, ...] = (
    CourseAliasMatch(
        course_type="ISG2",
        course_code="ISG302",
        course_name_alias="İş Sağlığı ve Güvenliği II",
    ),
    CourseAliasMatch(
        course_type="ISG2",
        course_code="ISG202",
        course_name_alias="İş Sağlığı ve Güvenliği 2",
    ),
    CourseAliasMatch(
        course_type="ISG2",
        course_code="ISG102",
        course_name_alias="Occupational Health and Safety II",
    ),
    CourseAliasMatch(
        course_type="ISG2",
        course_code="OHS302",
        course_name_alias="Occupational Health and Safety 2",
    ),
    CourseAliasMatch(
        course_type="ISG1",
        course_code="ISG101",
        course_name_alias="İş Sağlığı ve Güvenliği I",
    ),
    CourseAliasMatch(
        course_type="ISG1",
        course_code="ISG103",
        course_name_alias="İş Sağlığı ve Güvenliği 1",
    ),
    CourseAliasMatch(
        course_type="ISG1",
        course_code="OHS101",
        course_name_alias="Occupational Health and Safety I",
    ),
    CourseAliasMatch(
        course_type="ISG1",
        course_code="OHS101",
        course_name_alias="Occupational Health and Safety 1",
    ),
)

_CLASS_YEAR_PATTERNS = (
    re.compile(r"(?:sinifi|sinif|class(?:\s+year)?)\s*[:\-]?\s*([1-8])\b"),
    re.compile(r"\b([1-8])\s*\.\s*sinif\b"),
)
_SEMESTER_NUM_RE = re.compile(r"\b([1-9]|1[0-6])\s*\.\s*(?:yariyil|donem|semester)\b")
_CLASS_TERM_RE = re.compile(r"\b([1-8])\s*\.\s*(?:sinif|yil)\s+(guz|bahar|fall|spring)\b")
_ACADEMIC_YEAR_TERM_RE = re.compile(
    r"\b(20\d{2})\s*[-/]\s*(20\d{2})\s+(?:egitim\s+ogretim\s+yili\s+)?(guz|bahar|yaz|fall|spring|summer)\b"
)
_ACADEMIC_YEAR_ONLY_RE = re.compile(r"\b(20\d{2})\s*[-/]\s*(20\d{2})\b")

_GRADE_TOKEN_RE = re.compile(
    r"(?:^|[\s|/\(\[])(AA|BA|BB|CB|CC|DC|DD|FD|FF|DZ|GR|MU|G)(?=$|[\s|/\)\],;])"
)
_IN_PROGRESS_RE = re.compile(r"\b(devam\s+ediyor|in[_\s]?progress|suruyor)\b")


def _fold_tr(text: str) -> str:
    """Fold Turkish diacritics and whitespace to lowercase ASCII for resilient matching."""
    folded = (
        text.replace("İ", "i")
        .replace("I", "i")
        .replace("ı", "i")
        .replace("Ş", "s")
        .replace("ş", "s")
        .replace("Ğ", "g")
        .replace("ğ", "g")
        .replace("Ü", "u")
        .replace("ü", "u")
        .replace("Ö", "o")
        .replace("ö", "o")
        .replace("Ç", "c")
        .replace("ç", "c")
        .lower()
    )
    return re.sub(r"\s+", " ", folded).strip()


def _normalize_code(code: str) -> str:
    return re.sub(r"[\s\-_]+", "", code.strip().upper())


def _detect_source_format(folded_full_text: str) -> TranscriptSourceFormat:
    if any(
        marker in folded_full_text
        for marker in ("e-devlet", "yuksekogretim kurulu", "barkod", "belge dogrulama", "turkiye.gov.tr")
    ):
        return "E_DEVLET"
    if any(
        marker in folded_full_text
        for marker in ("ogrenci bilgi sistemi", "obs", "not dokum", "transkript")
    ):
        return "OBS"
    return "UNKNOWN"


def _map_term_word(word: str) -> CourseTerm:
    if word in ("guz", "fall"):
        return "FALL"
    return "SPRING"


@dataclass(slots=True)
class _CourseOccurrence:
    course_type: CourseType
    course_code: str | None
    course_name: str | None
    grade: str | None
    year_index: int | None
    term: CourseTerm | None
    term_label: str | None
    matched_by_code: bool
    sequence_order: int


@dataclass(slots=True)
class ParsedTranscriptResult:
    source_format: TranscriptSourceFormat
    snapshot: TranscriptSnapshot
    low_confidence_fields: list[str]
    warnings: list[str]


def _build_match_rules(
    aliases: list[CourseAliasMatch] | None,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]], list[tuple[str, str]], list[tuple[str, str]]]:
    combined = list(aliases or []) + list(_DEFAULT_ALIASES)

    isg2_codes: list[tuple[str, str]] = []
    isg1_codes: list[tuple[str, str]] = []
    isg2_names: list[tuple[str, str]] = []
    isg1_names: list[tuple[str, str]] = []

    seen_codes: set[tuple[str, str]] = set()
    seen_names: set[tuple[str, str]] = set()

    for entry in combined:
        norm_code = _normalize_code(entry.course_code)
        if norm_code and (entry.course_type, norm_code) not in seen_codes:
            seen_codes.add((entry.course_type, norm_code))
            target = isg2_codes if entry.course_type == "ISG2" else isg1_codes
            target.append((norm_code, entry.course_code.strip().upper()))

        folded_name = _fold_tr(entry.course_name_alias)
        if folded_name and (entry.course_type, folded_name) not in seen_names:
            seen_names.add((entry.course_type, folded_name))
            target_names = isg2_names if entry.course_type == "ISG2" else isg1_names
            target_names.append((folded_name, entry.course_name_alias.strip()))

    # Sort longer names first so "ii" / "2" always evaluates before "i" / "1".
    isg2_names.sort(key=lambda item: -len(item[0]))
    isg1_names.sort(key=lambda item: -len(item[0]))
    return isg2_codes, isg1_codes, isg2_names, isg1_names


def _match_line_course(
    raw_line: str,
    folded_line: str,
    isg2_codes: list[tuple[str, str]],
    isg1_codes: list[tuple[str, str]],
    isg2_names: list[tuple[str, str]],
    isg1_names: list[tuple[str, str]],
) -> tuple[CourseType, str | None, str | None, bool, int] | None:
    """Match a line against ISG2 first, then ISG1; returns (type, code, name, by_code, tail_idx)."""
    upper_line = raw_line.upper()

    for course_type, code_pairs, name_pairs in (
        ("ISG2", isg2_codes, isg2_names),
        ("ISG1", isg1_codes, isg1_names),
    ):
        for norm_code, display_code in code_pairs:
            pattern = re.compile(rf"(?<![A-Z0-9]){re.escape(norm_code)}(?![A-Z0-9])")
            compact_upper = re.sub(r"(\b[A-Z]{2,5})\s+(\d{2,4}\b)", r"\1\2", upper_line)
            match = pattern.search(compact_upper)
            if match is not None:
                matched_name: str | None = None
                for folded_name, display_name in name_pairs:
                    if folded_name in folded_line:
                        matched_name = display_name
                        break
                return course_type, display_code, matched_name, True, match.end()

        for folded_name, display_name in name_pairs:
            # Ensure Roman "i" does not match inside "ii".
            escaped = re.escape(folded_name)
            if folded_name.endswith(" i"):
                escaped = escaped + r"(?!i)"
            name_re = re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])")
            m_name = name_re.search(folded_line)
            if m_name is not None:
                return course_type, None, display_name, False, m_name.end()

    return None


def _extract_grade(tail_raw: str, tail_folded: str) -> str | None:
    if _IN_PROGRESS_RE.search(tail_folded):
        return "IN_PROGRESS"
    matches = _GRADE_TOKEN_RE.findall(tail_raw.upper())
    if matches:
        return matches[-1]
    return None


def _resolve_course_snapshot(
    occurrences: list[_CourseOccurrence],
) -> tuple[CourseSnapshot, list[str]]:
    if not occurrences:
        return CourseSnapshot(detected=False, confidence="LOW"), []

    passed = [o for o in occurrences if classify_grade(o.grade) == "PASSED"]
    retake_detected = len(occurrences) > 1
    retake_note: str | None = None
    warnings: list[str] = []

    if passed:
        chosen = passed[0]
        if retake_detected:
            later_attempts = [o for o in occurrences if o.sequence_order > chosen.sequence_order]
            term_desc = chosen.term_label or (
                f"{chosen.year_index}. Sınıf" if chosen.year_index is not None else "ilk geçiş"
            )
            if later_attempts:
                retake_note = (
                    f"Ders birden fazla kez alınmış; ilk başarılı olunan kayıt "
                    f"({term_desc}, {chosen.grade}) esas alındı."
                )
            else:
                retake_note = (
                    f"Önceki başarısız denemeler sonrası ilk başarılı kayıt "
                    f"({term_desc}, {chosen.grade}) esas alındı."
                )
            warnings.append(retake_note)
    else:
        chosen = occurrences[-1]
        if retake_detected:
            retake_note = (
                "Ders transkriptte birden fazla kez yer alıyor; en güncel kayıt esas alındı."
            )
            warnings.append(retake_note)

    confidence: ConfidenceLevel
    grade_cat = classify_grade(chosen.grade)
    if (
        chosen.grade is None
        or chosen.year_index is None
        or chosen.term is None
        or (grade_cat == "EXEMPT_REVIEW" and chosen.year_index is None)
    ):
        confidence = "LOW"
    elif grade_cat == "EXEMPT_REVIEW":
        confidence = "MEDIUM"
    elif chosen.matched_by_code:
        confidence = "HIGH"
    else:
        confidence = "MEDIUM"

    return (
        CourseSnapshot(
            detected=True,
            course_code=chosen.course_code,
            course_name=chosen.course_name,
            grade=chosen.grade,
            passed_academic_year_index=chosen.year_index,
            passed_term=chosen.term,
            term_label=chosen.term_label,
            confidence=confidence,
            retake_detected=retake_detected,
            retake_note=retake_note,
        ),
        warnings,
    )


def parse_transcript_pdf(
    pdf_bytes: bytes,
    *,
    aliases: list[CourseAliasMatch] | None = None,
    max_bytes: int = DEFAULT_MAX_UPLOAD_BYTES,
) -> ParsedTranscriptResult:
    """Parse a digital e-Devlet/OBS PDF transcript strictly in RAM without OCR or disk writes."""
    if not pdf_bytes:
        raise ApiError(
            status_code=415,
            code="INVALID_PDF_FILE",
            message="Geçersiz veya boş PDF dosyası.",
        )
    if len(pdf_bytes) > max_bytes:
        raise ApiError(
            status_code=413,
            code="FILE_TOO_LARGE",
            message="PDF dosyası en fazla 5 MB olabilir.",
            details={"max_bytes": max_bytes},
        )
    if not pdf_bytes.lstrip().startswith(b"%PDF-"):
        raise ApiError(
            status_code=415,
            code="INVALID_PDF_FILE",
            message="Yüklenen dosya geçerli bir PDF biçiminde değil.",
        )

    try:
        with pymupdf.open(stream=io.BytesIO(pdf_bytes), filetype="pdf") as doc:
            pages_text = [page.get_text("text") for page in doc]
    except Exception as exc:  # noqa: BLE001
        raise ApiError(
            status_code=415,
            code="INVALID_PDF_FILE",
            message="PDF dosyası okunamadı veya bozuk.",
        ) from exc

    full_text = "\n".join(pages_text)
    if len(re.sub(r"\s+", "", full_text)) < 20:
        raise ApiError(
            status_code=415,
            code="PDF_NO_TEXT_LAYER",
            message=(
                "Taranmış veya metin katmanı olmayan PDF dosyaları desteklenmez. "
                "Lütfen e-Devlet veya OBS üzerinden dijital transkript PDF'i indirin."
            ),
        )

    folded_full = _fold_tr(full_text)
    source_format = _detect_source_format(folded_full)

    raw_lines = [line.strip() for line in full_text.splitlines() if line.strip()]
    folded_lines = [_fold_tr(line) for line in raw_lines]

    # Pass 1: discover earliest calendar academic year to normalize year indices (1, 2, ...).
    calendar_start_years = [int(m.group(1)) for line in folded_lines for m in [_ACADEMIC_YEAR_ONLY_RE.search(line)] if m]
    min_calendar_year = min(calendar_start_years) if calendar_start_years else None

    isg2_codes, isg1_codes, isg2_names, isg1_names = _build_match_rules(aliases)

    current_year_index: int | None = None
    current_term: CourseTerm | None = None
    current_term_label: str | None = None
    observed_max_year: int | None = None

    isg1_occurrences: list[_CourseOccurrence] = []
    isg2_occurrences: list[_CourseOccurrence] = []

    for idx, (raw_line, folded_line) in enumerate(zip(raw_lines, folded_lines)):
        sem_match = _SEMESTER_NUM_RE.search(folded_line)
        class_term_match = _CLASS_TERM_RE.search(folded_line)
        acad_term_match = _ACADEMIC_YEAR_TERM_RE.search(folded_line)

        if sem_match is not None:
            sem_no = int(sem_match.group(1))
            current_year_index = min(10, (sem_no + 1) // 2)
            current_term = "FALL" if sem_no % 2 == 1 else "SPRING"
            current_term_label = raw_line
            observed_max_year = max(observed_max_year or 1, current_year_index)
        elif class_term_match is not None:
            current_year_index = min(10, int(class_term_match.group(1)))
            current_term = _map_term_word(class_term_match.group(2))
            current_term_label = raw_line
            observed_max_year = max(observed_max_year or 1, current_year_index)
        elif acad_term_match is not None and min_calendar_year is not None:
            start_yr = int(acad_term_match.group(1))
            current_year_index = max(1, min(10, start_yr - min_calendar_year + 1))
            current_term = _map_term_word(acad_term_match.group(3))
            current_term_label = raw_line
            observed_max_year = max(observed_max_year or 1, current_year_index)

        matched = _match_line_course(
            raw_line,
            folded_line,
            isg2_codes,
            isg1_codes,
            isg2_names,
            isg1_names,
        )
        if matched is None:
            continue

        course_type, display_code, display_name, by_code, tail_pos = matched
        tail_raw = raw_line[tail_pos:] if by_code else raw_line
        tail_folded = _fold_tr(tail_raw)
        grade = _extract_grade(tail_raw, tail_folded)

        # Look ahead 1 line if grade sits in a wrapped PDF table cell.
        if grade is None and idx + 1 < len(raw_lines):
            next_raw = raw_lines[idx + 1]
            next_folded = folded_lines[idx + 1]
            if not _match_line_course(
                next_raw,
                next_folded,
                isg2_codes,
                isg1_codes,
                isg2_names,
                isg1_names,
            ):
                grade = _extract_grade(next_raw, next_folded)

        occ = _CourseOccurrence(
            course_type=course_type,
            course_code=display_code,
            course_name=display_name,
            grade=grade,
            year_index=current_year_index,
            term=current_term,
            term_label=current_term_label,
            matched_by_code=by_code,
            sequence_order=idx,
        )
        if course_type == "ISG2":
            isg2_occurrences.append(occ)
        else:
            isg1_occurrences.append(occ)

    class_year: int | None = None
    class_year_confidence: ConfidenceLevel = "LOW"
    for pattern in _CLASS_YEAR_PATTERNS:
        m = pattern.search(folded_full)
        if m is not None:
            class_year = int(m.group(1))
            class_year_confidence = "HIGH"
            break

    if class_year is None:
        if observed_max_year is not None:
            class_year = observed_max_year
            class_year_confidence = "MEDIUM"
        else:
            class_year = 1
            class_year_confidence = "LOW"

    isg1_snapshot, isg1_warnings = _resolve_course_snapshot(isg1_occurrences)
    isg2_snapshot, isg2_warnings = _resolve_course_snapshot(isg2_occurrences)

    snapshot = TranscriptSnapshot(
        current_class_year=class_year,
        class_year_confidence=class_year_confidence,
        isg1=isg1_snapshot,
        isg2=isg2_snapshot,
        only_internship_remaining=False,
    )

    warnings = [*isg1_warnings, *isg2_warnings]
    low_confidence_fields: list[str] = []
    if snapshot.class_year_confidence == "LOW":
        low_confidence_fields.append("current_class_year")
    if snapshot.isg1.detected and snapshot.isg1.confidence == "LOW":
        low_confidence_fields.append("isg1")
    if snapshot.isg2.detected and snapshot.isg2.confidence == "LOW":
        low_confidence_fields.append("isg2")
    if not snapshot.isg1.detected and not snapshot.isg2.detected:
        warnings.append(
            "Transkriptte İSG 1 veya İSG 2 dersi otomatik tespit edilemedi; "
            "lütfen ders bilgilerinizi kontrol edip manuel onaylayın."
        )

    return ParsedTranscriptResult(
        source_format=source_format,
        snapshot=snapshot,
        low_confidence_fields=low_confidence_fields,
        warnings=warnings,
    )
