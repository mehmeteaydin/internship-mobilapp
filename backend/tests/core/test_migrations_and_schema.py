from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.doc_generator.models import DocumentTemplate
from app.modules.rules_engine.models import RuleSet
from tests.core.conftest import BACKEND_DIR

EXPECTED_ALL_TABLES = {
    "admin_users",
    "admin_refresh_sessions",
    "audit_logs",
    "rule_sets",
    "course_aliases",
    "academic_periods",
    "calendar_days",
    "document_templates",
    "rag_sources",
    "rag_documents",
    "rag_reindex_jobs",
}


def _make_alembic_config(async_db_url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.attributes["database_url"] = async_db_url
    return cfg


def test_alembic_has_single_linear_head() -> None:
    cfg = _make_alembic_config("sqlite+aiosqlite:///:memory:")
    script = ScriptDirectory.from_config(cfg)
    heads = script.get_heads()
    assert heads == ["20261127_01_rag"]

    revisions = [rev.revision for rev in script.walk_revisions()]
    assert revisions == ["20261127_01_rag", "20261126_01_core"]


def test_alembic_upgrade_downgrade_and_partial_unique_constraints(tmp_path: Path) -> None:
    db_file = tmp_path / "alembic_test.db"
    cfg = _make_alembic_config(f"sqlite+aiosqlite:///{db_file}")

    command.upgrade(cfg, "head")

    sync_engine = create_engine(f"sqlite:///{db_file}")
    try:
        tables = set(inspect(sync_engine).get_table_names())
        assert EXPECTED_ALL_TABLES.issubset(tables)

        now = datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc)
        with Session(sync_engine) as session:
            # 1) Active template for key A succeeds
            t1 = DocumentTemplate(
                id="tpl-1",
                template_key="internship_application_form",
                name="Form v1",
                version="1.0.0",
                file_path="assets/templates/f1.docx",
                checksum="sha256:aaa",
                placeholders_json=["student_name"],
                is_active=True,
                uploaded_by="admin@univ.edu.tr",
                created_at=now,
                updated_at=now,
            )
            # 2) Inactive template with same key A succeeds
            t2 = DocumentTemplate(
                id="tpl-2",
                template_key="internship_application_form",
                name="Form v0",
                version="0.9.0",
                file_path="assets/templates/f0.docx",
                checksum="sha256:bbb",
                placeholders_json=["student_name"],
                is_active=False,
                uploaded_by="admin@univ.edu.tr",
                created_at=now,
                updated_at=now,
            )
            # 3) Active template with different key B succeeds
            t3 = DocumentTemplate(
                id="tpl-3",
                template_key="sgk_agreement_form",
                name="SGK Form v1",
                version="1.0.0",
                file_path="assets/templates/sgk1.docx",
                checksum="sha256:ccc",
                placeholders_json=["student_name"],
                is_active=True,
                uploaded_by="admin@univ.edu.tr",
                created_at=now,
                updated_at=now,
            )
            session.add_all([t1, t2, t3])
            session.commit()

            # 4) Second active non-archived template with key A fails partial unique index
            session.add(
                DocumentTemplate(
                    id="tpl-4",
                    template_key="internship_application_form",
                    name="Form v2",
                    version="2.0.0",
                    file_path="assets/templates/f2.docx",
                    checksum="sha256:ddd",
                    placeholders_json=["student_name"],
                    is_active=True,
                    uploaded_by="admin@univ.edu.tr",
                    created_at=now,
                    updated_at=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()

            # 5) Duplicate (template_key, version) fails unique constraint
            session.add(
                DocumentTemplate(
                    id="tpl-5",
                    template_key="internship_application_form",
                    name="Form v0 dup",
                    version="0.9.0",
                    file_path="assets/templates/f0_dup.docx",
                    checksum="sha256:eee",
                    placeholders_json=["student_name"],
                    is_active=False,
                    uploaded_by="admin@univ.edu.tr",
                    created_at=now,
                    updated_at=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()

            # 6) RuleSet: one PUBLISHED + multiple DRAFT/ARCHIVED succeeds
            session.add_all(
                [
                    RuleSet(
                        id="rs-pub-1",
                        version_tag="v3.1.0",
                        academic_year="2026-2027",
                        config_json={"schema_version": "3.1"},
                        status="PUBLISHED",
                        lock_version=1,
                        effective_from=date(2026, 11, 24),
                        created_by="admin@univ.edu.tr",
                        approved_by="Komisyon",
                        created_at=now,
                    ),
                    RuleSet(
                        id="rs-draft-1",
                        version_tag="v3.2.0-draft",
                        academic_year="2026-2027",
                        config_json={"schema_version": "3.1"},
                        status="DRAFT",
                        lock_version=1,
                        effective_from=date(2026, 11, 25),
                        created_by="admin@univ.edu.tr",
                        created_at=now,
                    ),
                    RuleSet(
                        id="rs-arch-1",
                        version_tag="v3.0.0",
                        academic_year="2025-2026",
                        config_json={"schema_version": "3.0"},
                        status="ARCHIVED",
                        lock_version=1,
                        effective_from=date(2025, 9, 1),
                        created_by="admin@univ.edu.tr",
                        created_at=now,
                    ),
                ]
            )
            session.commit()

            # 7) Second PUBLISHED RuleSet fails partial unique index
            session.add(
                RuleSet(
                    id="rs-pub-2",
                    version_tag="v3.3.0",
                    academic_year="2026-2027",
                    config_json={"schema_version": "3.1"},
                    status="PUBLISHED",
                    lock_version=1,
                    effective_from=date(2026, 11, 26),
                    created_by="admin@univ.edu.tr",
                    created_at=now,
                )
            )
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()
    finally:
        sync_engine.dispose()

    # Downgrade cleanly drops all 11 tables, then upgrade cleanly recreates them
    command.downgrade(cfg, "base")
    sync_engine_check = create_engine(f"sqlite:///{db_file}")
    try:
        remaining = set(inspect(sync_engine_check).get_table_names())
        assert not (EXPECTED_ALL_TABLES & remaining)
    finally:
        sync_engine_check.dispose()

    command.upgrade(cfg, "head")
    sync_engine_reapply = create_engine(f"sqlite:///{db_file}")
    try:
        recreated = set(inspect(sync_engine_reapply).get_table_names())
        assert EXPECTED_ALL_TABLES.issubset(recreated)
    finally:
        sync_engine_reapply.dispose()


@pytest.mark.asyncio
async def test_sqlite_engine_enables_foreign_keys_pragma() -> None:
    from sqlalchemy import text

    from app.core.database import create_async_engine_for_url

    engine = create_async_engine_for_url("sqlite+aiosqlite:///:memory:")
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("PRAGMA foreign_keys"))
            assert result.scalar_one() == 1
    finally:
        await engine.dispose()


def test_alembic_check_detects_no_model_drift(tmp_path: Path) -> None:
    db_file = tmp_path / "alembic_check_test.db"
    cfg = _make_alembic_config(f"sqlite+aiosqlite:///{db_file}")

    command.upgrade(cfg, "head")
    command.check(cfg)
