from __future__ import annotations

import html

import pymupdf
import pytest

from app.core.errors import ApiError
from app.modules.transcript_parser.diff import (
    compute_snapshot_diff,
    normalize_snapshot_for_hash,
)
from app.modules.transcript_parser.parser import parse_transcript_pdf
from app.modules.transcript_parser.schemas import (
    CourseAliasMatch,
    CourseSnapshot,
    TranscriptSnapshot,
)


def _make_digital_pdf(lines: list[str]) -> bytes:
    """Create a real digital PDF entirely in RAM (zero disk IO)."""
    doc = pymupdf.open()
    page = doc.new_page()
    body = "<br/>".join(html.escape(line) for line in lines)
    page.insert_htmlbox(pymupdf.Rect(36, 36, 560, 800), f"<p style='font-size:10pt'>{body}</p>")
    data = doc.tobytes()
    doc.close()
    return data


def _make_positioned_pdf(rows: list[tuple[float, float, str]]) -> bytes:
    """Create a synthetic coordinate-positioned PDF (A4) replicating 2-column / tabular layouts."""
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    for x, y, text in rows:
        page.insert_text((x, y), text, fontsize=8, fontname="helv")
    data = doc.tobytes()
    doc.close()
    return data


def _make_scanned_image_only_pdf() -> bytes:
    """Create a PDF with graphical shapes only and zero text layer."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.draw_rect(pymupdf.Rect(50, 50, 400, 600), color=(0, 0, 0), width=2)
    data = doc.tobytes()
    doc.close()
    return data


def test_parse_edevlet_digital_pdf_extracts_isg1_and_class_year() -> None:
    pdf_bytes = _make_digital_pdf(
        [
            "T.C. YÜKSEKÖĞRETİM KURULU — e-Devlet Barkodlu Transkript Belgesi",
            "Sınıfı: 2",
            "2025-2026 Güz Dönemi (1. Yarıyıl)",
            "MAT101 Matematik I 6 BB",
            "ISG101 İş Sağlığı ve Güvenliği I 2 AA",
        ]
    )
    parsed = parse_transcript_pdf(pdf_bytes)
    assert parsed.source_format == "E_DEVLET"
    assert parsed.snapshot.current_class_year == 2
    assert parsed.snapshot.class_year_confidence == "HIGH"
    assert parsed.snapshot.isg1.detected is True
    assert parsed.snapshot.isg1.course_code == "ISG101"
    assert parsed.snapshot.isg1.grade == "AA"
    assert parsed.snapshot.isg1.passed_academic_year_index == 1
    assert parsed.snapshot.isg1.passed_term == "FALL"
    assert parsed.snapshot.isg1.confidence == "HIGH"
    assert parsed.snapshot.isg2.detected is False
    assert parsed.low_confidence_fields == []


def test_parse_obs_pdf_distinguishes_isg2_from_isg1_with_custom_aliases() -> None:
    pdf_bytes = _make_digital_pdf(
        [
            "Öğrenci Bilgi Sistemi (OBS) — Not Döküm Belgesi",
            "3. Sınıf",
            "2024-2025 Güz",
            "OHS101 Occupational Health and Safety I 2 BB",
            "2026-2027 Bahar",
            "OHS302 Occupational Health and Safety II 2 AA",
        ]
    )
    aliases = [
        CourseAliasMatch(
            course_type="ISG1",
            course_code="OHS101",
            course_name_alias="Occupational Health and Safety I",
        ),
        CourseAliasMatch(
            course_type="ISG2",
            course_code="OHS302",
            course_name_alias="Occupational Health and Safety II",
        ),
    ]
    parsed = parse_transcript_pdf(pdf_bytes, aliases=aliases)
    assert parsed.source_format == "OBS"
    assert parsed.snapshot.current_class_year == 3
    assert parsed.snapshot.isg1.detected is True
    assert parsed.snapshot.isg1.course_code == "OHS101"
    assert parsed.snapshot.isg1.grade == "BB"
    assert parsed.snapshot.isg1.passed_academic_year_index == 1
    assert parsed.snapshot.isg1.passed_term == "FALL"

    assert parsed.snapshot.isg2.detected is True
    assert parsed.snapshot.isg2.course_code == "OHS302"
    assert parsed.snapshot.isg2.grade == "AA"
    assert parsed.snapshot.isg2.passed_academic_year_index == 3
    assert parsed.snapshot.isg2.passed_term == "SPRING"


def test_parse_retake_transcript_picks_first_successful_attempt() -> None:
    pdf_bytes = _make_digital_pdf(
        [
            "OBS Not Döküm Belgesi — Sınıf: 3",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 FF",
            "2. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 CC",
            "3. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 AA",
        ]
    )
    parsed = parse_transcript_pdf(pdf_bytes)
    assert parsed.snapshot.isg1.detected is True
    assert parsed.snapshot.isg1.grade == "CC"  # First PASSED attempt (not later AA upgrade!)
    assert parsed.snapshot.isg1.passed_academic_year_index == 1
    assert parsed.snapshot.isg1.passed_term == "SPRING"
    assert parsed.snapshot.isg1.retake_detected is True
    assert parsed.snapshot.isg1.retake_note is not None
    assert parsed.warnings


def test_parse_failed_then_in_progress_picks_latest_attempt() -> None:
    pdf_bytes = _make_digital_pdf(
        [
            "e-Devlet Transkript Belgesi — Sınıf: 2",
            "1. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 DZ",
            "3. Yarıyıl",
            "ISG101 İş Sağlığı ve Güvenliği I 2 Devam Ediyor",
        ]
    )
    parsed = parse_transcript_pdf(pdf_bytes)
    assert parsed.snapshot.isg1.detected is True
    assert parsed.snapshot.isg1.grade == "IN_PROGRESS"
    assert parsed.snapshot.isg1.passed_academic_year_index == 2
    assert parsed.snapshot.isg1.passed_term == "FALL"
    assert parsed.snapshot.isg1.retake_detected is True


def test_parse_rejects_scanned_corrupt_empty_and_oversized_files() -> None:
    # Scanned / image-only PDF -> 415 PDF_NO_TEXT_LAYER
    with pytest.raises(ApiError) as no_text_err:
        parse_transcript_pdf(_make_scanned_image_only_pdf())
    assert no_text_err.value.status_code == 415
    assert no_text_err.value.code == "PDF_NO_TEXT_LAYER"

    # Empty / non-PDF / corrupt PDF -> 415 INVALID_PDF_FILE
    for bad_bytes in (b"", b"not a pdf at all", b"%PDF-1.7\ncorrupted-body"):
        with pytest.raises(ApiError) as invalid_err:
            parse_transcript_pdf(bad_bytes)
        assert invalid_err.value.status_code == 415
        assert invalid_err.value.code == "INVALID_PDF_FILE"

    # Oversized (> 5 MB) -> 413 FILE_TOO_LARGE
    oversized = b"%PDF-1.4\n" + (b"0" * 5_242_881)
    with pytest.raises(ApiError) as size_err:
        parse_transcript_pdf(oversized)
    assert size_err.value.status_code == 413
    assert size_err.value.code == "FILE_TOO_LARGE"


def test_compute_snapshot_diff_detects_eligibility_changes_and_ignores_metadata() -> None:
    parsed = TranscriptSnapshot(
        current_class_year=2,
        class_year_confidence="HIGH",
        isg1=CourseSnapshot(
            detected=True,
            course_code="ISG101",
            grade="CC",
            passed_academic_year_index=1,
            passed_term="FALL",
            confidence="LOW",
        ),
        isg2=CourseSnapshot(detected=False, confidence="LOW"),
        only_internship_remaining=False,
    )

    # Changing only cosmetic UI/confidence metadata -> diff is empty
    cosmetic_only = parsed.model_copy(
        update={
            "class_year_confidence": "MEDIUM",
            "isg1": parsed.isg1.model_copy(
                update={"confidence": "HIGH", "grade": " cc ", "term_label": "1. Yarıyıl"}
            ),
        }
    )
    assert compute_snapshot_diff(parsed, cosmetic_only) == []
    assert normalize_snapshot_for_hash(parsed)["current_class_year"] == 2

    # Modifying grade, term, class year, and ISG2 detection -> exact modified fields reported
    edited = parsed.model_copy(
        update={
            "current_class_year": 3,
            "only_internship_remaining": True,
            "isg1": parsed.isg1.model_copy(
                update={"grade": "AA", "passed_term": "SPRING", "passed_academic_year_index": 2}
            ),
            "isg2": CourseSnapshot(
                detected=True,
                course_code="ISG302",
                grade="BB",
                passed_academic_year_index=3,
                passed_term="SPRING",
            ),
        }
    )
    diff_fields = compute_snapshot_diff(parsed, edited)
    assert diff_fields == [
        "current_class_year",
        "isg1.grade",
        "isg1.passed_academic_year_index",
        "isg1.passed_term",
        "isg2.course_code",
        "isg2.detected",
        "isg2.grade",
        "isg2.passed_academic_year_index",
        "isg2.passed_term",
        "only_internship_remaining",
    ]


def test_parse_two_column_obisis_tr_layout_extracts_yz108_and_yz310_without_column_bleed() -> None:
    pdf_bytes = _make_positioned_pdf(
        [
            (18, 40, "ERCIYES UNIVERSITESI NOT DOKUM BELGESI"),
            (18, 60, "Sinifi : 3"),
            (310, 60, "https://bd.erciyes.edu.tr"),
            (18, 110, "1. Yil Guz Donemi"),
            (308, 110, "1. Yil Bahar Donemi"),
            (18, 130, "AI 115 INKLAP TARIHI I Z TR 2 0 2 FF Kaldi"),
            (308, 130, "YZ 108 OCCUPATIONAL HEALTH AND SAFETY-I Z EN 2 0 2 BA Gecti"),
            (18, 220, "3. Yil Guz Donemi"),
            (308, 220, "3. Yil Bahar Donemi"),
            (18, 240, "YZ 309 COMPUTER ARCHITECTURE Z EN 3 0 5 AA Gecti"),
            (308, 240, "YZ 310 OCCUPATIONAL HEALTH AND SAFETY-II Z EN 2 0 2 CB Gecti"),
        ]
    )
    parsed = parse_transcript_pdf(pdf_bytes)
    assert parsed.source_format == "OBS"
    assert parsed.snapshot.current_class_year == 3
    assert parsed.snapshot.class_year_confidence == "HIGH"

    assert parsed.snapshot.isg1.detected is True
    assert parsed.snapshot.isg1.course_code == "YZ 108"
    assert parsed.snapshot.isg1.grade == "BA"
    assert parsed.snapshot.isg1.passed_academic_year_index == 1
    assert parsed.snapshot.isg1.passed_term == "SPRING"
    assert parsed.snapshot.isg1.confidence == "HIGH"
    assert parsed.snapshot.isg1.retake_detected is False

    assert parsed.snapshot.isg2.detected is True
    assert parsed.snapshot.isg2.course_code == "YZ 310"
    assert parsed.snapshot.isg2.grade == "CB"
    assert parsed.snapshot.isg2.passed_academic_year_index == 3
    assert parsed.snapshot.isg2.passed_term == "SPRING"
    assert parsed.snapshot.isg2.confidence == "HIGH"
    assert parsed.snapshot.isg2.retake_detected is False


def test_parse_two_column_obisis_eng_layout_and_et_exemption_grade() -> None:
    from app.modules.rules_engine.evaluator import classify_grade

    assert classify_grade("ET") == "EXEMPT_REVIEW"

    pdf_bytes = _make_positioned_pdf(
        [
            (18, 40, "ERCIYES UNIVERSITY TRANSCRIPT"),
            (225, 65, "Year (Grade) : 4"),
            (310, 80, "https://bd.erciyes.edu.tr"),
            (18, 120, "1. Year Fall"),
            (308, 120, "1. Year Spring"),
            (308, 140, "YZ 108 OCCUPATIONAL HEALTH AND SAFETY-I R EN 2 0 2 ET Exempt"),
            (18, 240, "3. Year Fall"),
            (308, 240, "3. Year Spring"),
            (308, 260, "YZ 310 OCCUPATIONAL HEALTH AND SAFETY-II R EN 2 0 2 CB Passed"),
        ]
    )
    parsed = parse_transcript_pdf(pdf_bytes)
    assert parsed.source_format == "OBS"
    assert parsed.snapshot.current_class_year == 4
    assert parsed.snapshot.class_year_confidence == "HIGH"
    assert parsed.snapshot.isg1.detected is True
    assert parsed.snapshot.isg1.grade == "ET"
    assert parsed.snapshot.isg1.confidence == "MEDIUM"
    assert parsed.snapshot.isg1.passed_academic_year_index == 1
    assert parsed.snapshot.isg1.passed_term == "SPRING"
    assert parsed.snapshot.isg2.detected is True
    assert parsed.snapshot.isg2.grade == "CB"
    assert parsed.snapshot.isg2.passed_academic_year_index == 3


def test_parse_edevlet_with_prep_year_bilingual_subrow_and_esd_g_marker() -> None:
    pdf_bytes = _make_digital_pdf(
        [
            "NOT DOKUM BELGESI (TRANSCRIPT) — https://www.turkiye.gov.tr/belge-dogrulama",
            "Sinifi / Donemi :3. Sinif / 6 Donem",
            "2022-2023 Guz Donemi Dersin Statusu Ogretim Dili AKTS Not Puan Aciklama",
            "(2022-2023 Fall Term) (Course Status) (Language) (ECTS) (Grade) (Points) (Comment)",
            "*YBDHAZIRLI INGILIZCE - HAZIRLIK Z Ing. 0 0 30 30 - HAZ G",
            "K (ENGLISH - PREPARATION)",
            "DNO: 0 GNO: 0 DSD: Basarili",
            "2022-2023 Bahar Donemi Dersin Statusu Ogretim Dili AKTS Not Puan Aciklama",
            "*YBDHAZIRLI INGILIZCE - HAZIRLIK Z Ing. 0 0 30 30 - HAZ G",
            "K (ENGLISH - PREPARATION)",
            "DNO: 0 GNO: 0 DSD: Basarili",
            "2023-2024 Bahar Donemi Dersin Statusu Ogretim Dili AKTS Not Puan Aciklama",
            "(2023-2024 Spring Term) (Course Status) (Language) (ECTS) (Grade) (Points) (Comment)",
            "103151_10315 OCCUPATIONAL HEALTH AND SAFETY-I Z Ing. 2 0 2 2 BA 269.5 ESD G",
            "10018 (OCCUPATIONAL HEALTH AND SAFETY-I)",
            "DNO: 3.10 GNO: 3.10",
            "2025-2026 Bahar Donemi Dersin Statusu Ogretim Dili AKTS Not Puan Aciklama",
            "103151_10315 OCCUPATIONAL HEALTH AND SAFETY-II Z Ing. 2 0 2 2 FF 0 ESD G",
            "10039 (OCCUPATIONAL HEALTH AND SAFETY-II)",
        ]
    )
    parsed = parse_transcript_pdf(pdf_bytes)
    assert parsed.source_format == "E_DEVLET"
    assert parsed.snapshot.current_class_year == 3
    assert parsed.snapshot.isg1.detected is True
    assert parsed.snapshot.isg1.course_code == "103151_10315/10018"
    assert parsed.snapshot.isg1.grade == "BA"
    assert parsed.snapshot.isg1.passed_academic_year_index == 1  # Prep year 2022 skipped!
    assert parsed.snapshot.isg1.passed_term == "SPRING"
    assert parsed.snapshot.isg1.retake_detected is False

    # Trailing "ESD G" must NOT mask real failing grade "FF" as passed "G"!
    assert parsed.snapshot.isg2.detected is True
    assert parsed.snapshot.isg2.course_code == "103151_10315/10039"
    assert parsed.snapshot.isg2.grade == "FF"
    assert parsed.snapshot.isg2.passed_academic_year_index == 3
    assert parsed.snapshot.isg2.retake_detected is False


def test_t02_class_year_inconsistency_downgrades_confidence_to_medium_without_mutating() -> None:
    pdf_bytes = _make_digital_pdf(
        [
            "NOT DOKUM BELGESI (TRANSCRIPT) — https://www.turkiye.gov.tr/belge-dogrulama",
            "Belge Tarihi: 15.12.2026",
            "Sinifi / Donemi : 3. Sinif / 6 Donem",
            "2023-2024 Guz Donemi Dersin Statusu Ogretim Dili AKTS Not Puan Aciklama",
            "YZ 107 IS SAGLIGI VE GUVENLIGI I Z Tr. 2 0 2 AA 4.0",
            "2025-2026 Bahar Donemi Dersin Statusu Ogretim Dili AKTS Not Puan Aciklama",
            "YZ 310 IS SAGLIGI VE GUVENLIGI II Z Tr. 2 0 2 CB 3.0",
        ]
    )
    parsed = parse_transcript_pdf(pdf_bytes)
    assert parsed.snapshot.current_class_year == 3  # Never mutated automatically!
    assert parsed.snapshot.class_year_confidence == "MEDIUM"
    assert any("sınıf" in w.lower() and "tutarsız" in w.lower() for w in parsed.warnings)
