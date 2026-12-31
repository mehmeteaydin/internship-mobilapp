from __future__ import annotations

import io
import re
from dataclasses import dataclass
from datetime import date
from typing import Any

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
DEFAULT_MAX_PDF_PAGES = 20

_DEFAULT_ALIASES: tuple[CourseAliasMatch, ...] = (
    CourseAliasMatch(
        course_type="ISG2",
        course_code="YZ 310",
        course_name_alias="Occupational Health and Safety-II",
    ),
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
        course_code="YZ 108",
        course_name_alias="Occupational Health and Safety-I",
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
    re.compile(r"(?:sinifi|sinif)(?:\s*/\s*donemi)?\s*[:\-]?\s*([1-8])\.?\b"),
    re.compile(r"\b([1-8])\s*\.\s*sinif\b"),
    re.compile(r"(?:year\s*\(\s*grade\s*\)|class(?:\s+year)?)\s*[:\-]?\s*([1-8])\b"),
    re.compile(r"\b([1-8])(?:st|nd|rd|th)\s+grade\b"),
)
_SEMESTER_NUM_RE = re.compile(r"\b([1-9]|1[0-6])\s*\.\s*(?:yariyil|donem|semester)\b")
_CLASS_TERM_RE = re.compile(r"\b([1-8])\s*\.\s*(?:sinif|yil|year)\s+(guz|bahar|fall|spring)\b")
_ACADEMIC_YEAR_TERM_RE = re.compile(
    r"\b(20\d{2})\s*[-/]\s*(20\d{2})\s+(?:egitim\s+ogretim\s+yili\s+)?(guz|bahar|yaz|fall|spring|summer)\b"
)
_ACADEMIC_YEAR_ONLY_RE = re.compile(r"\b(20\d{2})\s*[-/]\s*(20\d{2})\b")

_EXPLICIT_LETTER_GRADE_RE = re.compile(
    r"(?:^|[\s|/\(\[])(AA|BA|BB|CB|CC|DC|DD|FD|FF|DZ|GR|MU|ET)(?=$|[\s|/\)\],;])"
)
_PASS_G_RE = re.compile(r"(?:^|[\s|/\(\[])(G)(?=$|[\s|/\)\],;])")
_IN_PROGRESS_RE = re.compile(r"\b(devam\s+ediyor|in[_\s]?progress|suruyor)\b")
_TRAILING_ESD_G_RE = re.compile(r"\b(?:esd|e[sş]d)\s+g\b", re.IGNORECASE)
_LEADING_COURSE_CODE_RE = re.compile(r"^([A-Z0-9*]{2,16}(?:_[A-Z0-9]{2,12}|\s+\d{2,4})?)\b")
_LEADING_DIGITS_RE = re.compile(r"^(\d{3,8})\b")

_BOILERPLATE_SUBSTRINGS = (
    "bu donem ders almamistir",
    "did not take courses",
    "donem not ortalamasi",
    "genel not ortalamasi",
    "donem ortalamasi",
    "semester grade point average",
    "cumulative gpa",
    "dno:",
    "gno:",
    "(gpa)",
    "not dokum belgesi",
    "belge dogrulama",
    "barkod",
    "erciyes university",
    "ders kodu",
    "course code",
    "hazirlik dersi",
    "preparation course",
)


def _fold_tr(text: str) -> str:
    """Fold Turkish diacritics and whitespace to lowercase ASCII while keeping hyphens."""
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


def _fold_name(text: str) -> str:
    """Normalize punctuation/hyphens into spaces for resilient course name comparison."""
    folded = _fold_tr(text)
    normalized = re.sub(r"[-–—_/:,.;()]+", " ", folded)
    return re.sub(r"\s+", " ", normalized).strip()


def _normalize_code(code: str) -> str:
    folded = _fold_tr(code).upper()
    return re.sub(r"[\s\-_]+", "", folded)


_GENERIC_COURSE_ROW_RE = re.compile(
    r"^(?:\*?\s*(?:[a-z]{2,5}\s?\d{3,4}|\d{5,7}_\d{4,6}))\b.*\b(?:aa|ba|bb|cb|cc|dc|dd|fd|ff|dz|gr|mu|et|g|devam)\b"
)


def _detect_source_format(folded_full_text: str) -> TranscriptSourceFormat:
    if any(
        marker in folded_full_text
        for marker in ("e-devlet", "yuksekogretim kurulu", "barkod", "belge dogrulama", "turkiye.gov.tr")
    ):
        return "E_DEVLET"
    if (
        any(
            marker in folded_full_text
            for marker in (
                "ogrenci bilgi sistemi",
                "obisis",
                "bd.erciyes.edu.tr",
                "not dokum",
                "transkript",
                "transcript",
            )
        )
        or re.search(r"\bobs\b", folded_full_text) is not None
    ):
        return "OBS"
    return "UNKNOWN"


def _map_term_word(word: str) -> CourseTerm:
    if word in ("guz", "fall"):
        return "FALL"
    return "SPRING"


def _has_term_header(text: str) -> bool:
    folded = _fold_tr(text)
    return bool(
        _SEMESTER_NUM_RE.search(folded)
        or _CLASS_TERM_RE.search(folded)
        or _ACADEMIC_YEAR_TERM_RE.search(folded)
    )


_DOC_DATE_DMY_RE = re.compile(
    r"(?:belge\s+tarihi|tarih|issue\s+date|date)\s*[:/\-]?\s*(\d{2})[./\-](\d{2})[./\-](20\d{2})"
)
_DOC_DATE_ISO_RE = re.compile(
    r"(?:belge\s+tarihi|tarih|issue\s+date|date)\s*[:/\-]?\s*(20\d{2})-(\d{2})-(\d{2})"
)


def _extract_document_date(folded_lines: list[str], folded_full: str) -> date | None:
    """Extract a labeled issue/document date from transcript text."""
    for source in (*folded_lines, folded_full):
        m_dmy = _DOC_DATE_DMY_RE.search(source)
        if m_dmy is not None:
            try:
                return date(int(m_dmy.group(3)), int(m_dmy.group(2)), int(m_dmy.group(1)))
            except ValueError:
                continue
        m_iso = _DOC_DATE_ISO_RE.search(source)
        if m_iso is not None:
            try:
                return date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
            except ValueError:
                continue
    return None


def _group_words_into_rows(
    words: list[tuple[Any, ...]],
    *,
    y_tolerance: float = 3.0,
) -> list[tuple[float, list[tuple[Any, ...]]]]:
    if not words:
        return []
    sorted_words = sorted(words, key=lambda w: (round(float(w[1]), 1), float(w[0])))
    rows: list[tuple[float, list[tuple[Any, ...]]]] = []
    current_y = float(sorted_words[0][1])
    current_row: list[tuple[Any, ...]] = [sorted_words[0]]

    for word in sorted_words[1:]:
        wy = float(word[1])
        if abs(wy - current_y) <= y_tolerance:
            current_row.append(word)
        else:
            current_row.sort(key=lambda w: float(w[0]))
            rows.append((current_y, current_row))
            current_y = wy
            current_row = [word]

    current_row.sort(key=lambda w: float(w[0]))
    rows.append((current_y, current_row))
    return rows


def _extract_structured_lines(doc: pymupdf.Document) -> tuple[list[str], str]:
    """Extract reading-order lines supporting both single-column e-Devlet and 2-column OBISIS PDFs."""
    raw_lines: list[str] = []
    full_text_parts: list[str] = []

    for page_index in range(doc.page_count):
        page = doc.load_page(page_index)
        page_text = page.get_text("text")
        full_text_parts.append(page_text)

        words = page.get_text("words")
        if not words:
            raw_lines.extend(line.strip() for line in page_text.splitlines() if line.strip())
            continue

        split_x = float(page.rect.width) * 0.50
        all_rows = _group_words_into_rows(words)

        split_y: float | None = None
        for row_y, row_words in all_rows:
            left_txt = " ".join(str(w[4]) for w in row_words if float(w[0]) < split_x)
            right_txt = " ".join(str(w[4]) for w in row_words if float(w[0]) >= split_x)
            if left_txt and right_txt and _has_term_header(left_txt) and _has_term_header(right_txt):
                split_y = row_y
                break

        if split_y is None:
            for _, row_words in all_rows:
                joined = " ".join(str(w[4]) for w in row_words).strip()
                if joined:
                    raw_lines.append(joined)
            continue

        for row_y, row_words in all_rows:
            if row_y < split_y - 2.0:
                joined = " ".join(str(w[4]) for w in row_words).strip()
                if joined:
                    raw_lines.append(joined)

        body_words = [w for w in words if float(w[1]) >= split_y - 2.0]
        left_words = [w for w in body_words if float(w[0]) < split_x]
        right_words = [w for w in body_words if float(w[0]) >= split_x]

        for col_words in (left_words, right_words):
            for _, row_words in _group_words_into_rows(col_words):
                joined = " ".join(str(w[4]) for w in row_words).strip()
                if joined:
                    raw_lines.append(joined)

    return raw_lines, "\n".join(full_text_parts)


def _compute_bachelor_year_baseline(folded_lines: list[str]) -> tuple[int | None, set[int]]:
    """Identify preparation-only academic calendar years and earliest bachelor calendar year."""
    all_years: set[int] = set()
    year_stats: dict[int, list[bool]] = {}
    active_cal_year: int | None = None

    for line in folded_lines:
        acad_term = _ACADEMIC_YEAR_TERM_RE.search(line)
        if acad_term is not None:
            active_cal_year = int(acad_term.group(1))
            all_years.add(active_cal_year)
            year_stats.setdefault(active_cal_year, [False, False])
            continue

        year_only = _ACADEMIC_YEAR_ONLY_RE.search(line)
        if year_only is not None and active_cal_year is None:
            all_years.add(int(year_only.group(1)))

        if active_cal_year is None:
            continue

        if any(bp in line for bp in _BOILERPLATE_SUBSTRINGS):
            continue
        if line.startswith("(") and line.endswith(")"):
            continue

        if "hazirlik" in line or "preparation" in line:
            year_stats[active_cal_year][0] = True
            continue

        if _extract_grade(line, line) is not None:
            year_stats[active_cal_year][1] = True

    prep_years = {yr for yr, (has_prep, has_non_prep) in year_stats.items() if has_prep and not has_non_prep}
    bachelor_years = sorted(yr for yr in all_years if yr not in prep_years)
    if bachelor_years:
        return bachelor_years[0], prep_years
    if all_years:
        return min(all_years), set()
    return None, set()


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
    # Set only when the transcript's own terms/date contradict the printed class year.
    computed_class_year: int | None = None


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

        norm_name = _fold_name(entry.course_name_alias)
        if norm_name and (entry.course_type, norm_name) not in seen_names:
            seen_names.add((entry.course_type, norm_name))
            target_names = isg2_names if entry.course_type == "ISG2" else isg1_names
            target_names.append((norm_name, entry.course_name_alias.strip()))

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
) -> tuple[CourseType, str | None, str | None, bool, str, str] | None:
    """Match a line against ISG2 first, then ISG1.

    Returns (type, code, name, by_code, tail_text, matched_norm_name).
    """
    upper_folded = _fold_tr(raw_line).upper()
    compact_upper = re.sub(r"(\b[A-Z]{2,5})\s+(\d{2,4}\b)", r"\1\2", upper_folded)
    name_folded = _fold_name(raw_line)

    candidates: tuple[tuple[CourseType, list[tuple[str, str]], list[tuple[str, str]]], ...] = (
        ("ISG2", isg2_codes, isg2_names),
        ("ISG1", isg1_codes, isg1_names),
    )
    for course_type, code_pairs, name_pairs in candidates:
        for norm_code, display_code in code_pairs:
            pattern = re.compile(rf"(?<![A-Z0-9]){re.escape(norm_code)}(?![A-Z0-9])")
            match = pattern.search(compact_upper)
            if match is not None:
                matched_name: str | None = None
                matched_norm = ""
                for candidate_norm, display_name in name_pairs:
                    if candidate_norm in name_folded:
                        matched_name = display_name
                        matched_norm = candidate_norm
                        break
                tail_text = compact_upper[match.end() :]
                return course_type, display_code, matched_name, True, tail_text, matched_norm

        for candidate_norm, display_name in name_pairs:
            # Ensure Roman "i" does not match inside "ii".
            escaped = re.escape(candidate_norm)
            if candidate_norm.endswith(" i"):
                escaped = escaped + r"(?!i)"
            name_re = re.compile(rf"(?<![a-z0-9]){escaped}(?![a-z0-9])")
            m_name = name_re.search(name_folded)
            if m_name is not None:
                inferred_code: str | None = None
                prefix_raw = raw_line.strip()
                m_code = _LEADING_COURSE_CODE_RE.match(prefix_raw)
                if m_code is not None and not prefix_raw.startswith("("):
                    candidate_code = m_code.group(1).lstrip("*")
                    if any(ch.isdigit() for ch in candidate_code):
                        inferred_code = candidate_code
                tail_text = name_folded[m_name.end() :]
                return course_type, inferred_code, display_name, False, tail_text, candidate_norm

    return None


def _extract_grade(tail_raw: str, tail_folded: str) -> str | None:
    if _IN_PROGRESS_RE.search(tail_folded):
        return "IN_PROGRESS"

    cleaned = _TRAILING_ESD_G_RE.sub(" ", tail_folded)
    letter_matches = _EXPLICIT_LETTER_GRADE_RE.findall(cleaned.upper())
    if letter_matches:
        return letter_matches[-1]

    pass_g_matches = _PASS_G_RE.findall(cleaned.upper())
    if pass_g_matches:
        return pass_g_matches[-1]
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
    max_pages: int = DEFAULT_MAX_PDF_PAGES,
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
            if doc.page_count > max_pages:
                raise ApiError(
                    status_code=422,
                    code="PDF_TOO_MANY_PAGES",
                    message=f"PDF dosyası en fazla {max_pages} sayfa olabilir.",
                    details={"max_pages": max_pages, "page_count": doc.page_count},
                )
            raw_lines, full_text = _extract_structured_lines(doc)
    except ApiError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ApiError(
            status_code=415,
            code="INVALID_PDF_FILE",
            message="PDF dosyası okunamadı veya bozuk.",
        ) from exc

    if len(re.sub(r"\s+", "", full_text)) < 20:
        raise ApiError(
            status_code=415,
            code="PDF_NO_TEXT_LAYER",
            message=(
                "Taranmış veya metin katmanı olmayan PDF dosyaları desteklenmez. "
                "Lütfen e-Devlet veya OBS üzerinden dijital transkript PDF'i indirin."
            ),
        )

    folded_lines = [_fold_tr(line) for line in raw_lines]
    folded_full = _fold_tr(" ".join(raw_lines) + "\n" + full_text)
    source_format = _detect_source_format(folded_full)

    min_calendar_year, prep_years = _compute_bachelor_year_baseline(folded_lines)
    isg2_codes, isg1_codes, isg2_names, isg1_names = _build_match_rules(aliases)

    current_year_index: int | None = None
    current_term: CourseTerm | None = None
    current_term_label: str | None = None
    observed_max_year: int | None = None
    observed_max_calendar_year: int | None = None

    isg1_occurrences: list[_CourseOccurrence] = []
    isg2_occurrences: list[_CourseOccurrence] = []
    has_generic_course_row = False

    for idx, (raw_line, folded_line) in enumerate(zip(raw_lines, folded_lines)):
        if not has_generic_course_row and _GENERIC_COURSE_ROW_RE.search(folded_line.strip()):
            has_generic_course_row = True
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
            clean_label = re.split(r"\s+(?:Dersin Statüsü|\(Course Status\))", raw_line, maxsplit=1)[0].strip()
            if start_yr in prep_years:
                current_year_index = None
                current_term = None
                current_term_label = clean_label
            else:
                new_year = max(1, min(10, start_yr - min_calendar_year + 1))
                new_term = _map_term_word(acad_term_match.group(3))
                if not (
                    raw_line.lstrip().startswith("(")
                    and current_year_index == new_year
                    and current_term == new_term
                    and current_term_label
                ):
                    current_term_label = clean_label
                current_year_index = new_year
                current_term = new_term
                observed_max_year = max(observed_max_year or 1, current_year_index)
                observed_max_calendar_year = max(observed_max_calendar_year or start_yr, start_yr)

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

        course_type, display_code, display_name, by_code, tail_raw, _ = matched
        tail_folded = _fold_tr(tail_raw)
        grade = _extract_grade(tail_raw, tail_folded)

        target_list = isg2_occurrences if course_type == "ISG2" else isg1_occurrences
        # Skip bilingual parenthesized sub-rows directly below an already parsed course row (e.g. "10018 (OCCUPATIONAL ...)").
        if (
            grade is None
            and "(" in raw_line
            and target_list
            and (idx - target_list[-1].sequence_order) <= 2
            and target_list[-1].term == current_term
            and target_list[-1].year_index == current_year_index
        ):
            sub_digits = _LEADING_DIGITS_RE.match(raw_line.strip())
            if sub_digits and target_list[-1].course_code and "_" in target_list[-1].course_code:
                target_list[-1].course_code = f"{target_list[-1].course_code}/{sub_digits.group(1)}"
            continue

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
        target_list.append(occ)

    has_any_course_row = has_generic_course_row or bool(isg1_occurrences or isg2_occurrences)
    if source_format == "UNKNOWN" and not has_any_course_row:
        raise ApiError(
            status_code=422,
            code="NOT_A_TRANSCRIPT",
            message=(
                "Bu dosya geçerli bir transkript belgesine benzemiyor. "
                "Lütfen e-Devlet veya OBİSİS üzerinden indirdiğiniz dijital transkript PDF'ini yükleyin."
            ),
        )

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
    doc_date = _extract_document_date(folded_lines, folded_full)
    computed_class_year: int | None = None
    if class_year_confidence == "HIGH":
        inconsistency_reason: str | None = None
        if observed_max_year is not None and observed_max_year > class_year:
            computed_class_year = observed_max_year
            inconsistency_reason = (
                f"Transkriptte yazan sınıf düzeyi ({class_year}) ile gözlenen en yüksek "
                f"dönem yılı ({observed_max_year}) tutarsız görünüyor; lütfen sınıfınızı kontrol edin."
            )
        elif (
            doc_date is not None
            and min_calendar_year is not None
            and observed_max_calendar_year is not None
        ):
            doc_acad_start = doc_date.year if doc_date.month >= 9 else doc_date.year - 1
            expected_from_doc = max(1, min(10, doc_acad_start - min_calendar_year + 1))
            if expected_from_doc != class_year and doc_acad_start >= observed_max_calendar_year:
                computed_class_year = expected_from_doc
                inconsistency_reason = (
                    f"Belge tarihi ({doc_date.strftime('%d.%m.%Y')}) ve son ders dönemine göre "
                    f"hesaplanan sınıf ({expected_from_doc}) ile transkriptte yazan sınıf düzeyi "
                    f"({class_year}) tutarsız görünüyor; lütfen sınıfınızı kontrol edin."
                )
        if inconsistency_reason is not None:
            class_year_confidence = "MEDIUM"
            snapshot.class_year_confidence = "MEDIUM"
            warnings.append(inconsistency_reason)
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
        computed_class_year=computed_class_year,
    )
