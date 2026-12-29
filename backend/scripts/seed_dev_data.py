from __future__ import annotations

import asyncio
import json
import os
import sys
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, get_settings  # noqa: E402
from app.core.database import get_engine, get_session_factory  # noqa: E402
from app.core.db_models import Base, RagBase  # noqa: E402, F401
from app.modules.academic_calendar.models import AcademicPeriod, CalendarDay  # noqa: E402
from app.modules.admin_auth.bootstrap import ensure_admin_user  # noqa: E402
from app.modules.doc_generator.models import DocumentTemplate  # noqa: E402
from app.modules.doc_generator.service import DocumentGeneratorService  # noqa: E402
from app.modules.rag_assistant.chunking import compute_sha256  # noqa: E402
from app.modules.rag_assistant.embeddings import build_default_embedder  # noqa: E402
from app.modules.rag_assistant.models import RagDocument, RagReindexJob, RagSource  # noqa: E402
from app.modules.rag_assistant.reindex_worker import index_single_source  # noqa: E402
from app.modules.rag_assistant.repository import RagRepository  # noqa: E402
from app.modules.rules_engine.models import CourseAlias, RuleSet  # noqa: E402
from app.modules.rules_engine.service import RulesEngineService  # noqa: E402

_EXTRA_ERCIYES_ALIASES: tuple[dict[str, str], ...] = (
    {
        "course_type": "ISG1",
        "course_code": "YZ 108",
        "course_name_alias": "Occupational Health and Safety-I",
    },
    {
        "course_type": "ISG2",
        "course_code": "YZ 310",
        "course_name_alias": "Occupational Health and Safety-II",
    },
)

# Official 2027 holiday dates verified against Diyanet İşleri Başkanlığı & Resmî Gazete.
# Dates already present in assets/mock_data/calendar_days.json (e.g. 2027-03-08, 2027-05-19)
# are skipped automatically by the uniqueness check on CalendarDay.date.
_EXTRA_2027_HOLIDAYS: tuple[dict[str, Any], ...] = (
    {
        "date": "2027-03-09",
        "name": "Ramazan Bayramı 1. Günü",
        "day_type": "PUBLIC_HOLIDAY",
        "is_half_day": False,
        "is_workday_override": False,
        "source": "Diyanet 2027 / Resmî Gazete",
    },
    {
        "date": "2027-03-10",
        "name": "Ramazan Bayramı 2. Günü",
        "day_type": "PUBLIC_HOLIDAY",
        "is_half_day": False,
        "is_workday_override": False,
        "source": "Diyanet 2027 / Resmî Gazete",
    },
    {
        "date": "2027-03-11",
        "name": "Ramazan Bayramı 3. Günü",
        "day_type": "PUBLIC_HOLIDAY",
        "is_half_day": False,
        "is_workday_override": False,
        "source": "Diyanet 2027 / Resmî Gazete",
    },
    {
        "date": "2027-05-01",
        "name": "Emek ve Dayanışma Günü",
        "day_type": "PUBLIC_HOLIDAY",
        "is_half_day": False,
        "is_workday_override": False,
        "source": "Resmî Gazete",
    },
    {
        "date": "2027-05-15",
        "name": "Kurban Bayramı Arifesi",
        "day_type": "PUBLIC_HOLIDAY",
        "is_half_day": True,
        "is_workday_override": False,
        "source": "Diyanet 2027 / Resmî Gazete",
    },
    {
        "date": "2027-05-16",
        "name": "Kurban Bayramı 1. Günü",
        "day_type": "PUBLIC_HOLIDAY",
        "is_half_day": False,
        "is_workday_override": False,
        "source": "Diyanet 2027 / Resmî Gazete",
    },
    {
        "date": "2027-05-17",
        "name": "Kurban Bayramı 2. Günü",
        "day_type": "PUBLIC_HOLIDAY",
        "is_half_day": False,
        "is_workday_override": False,
        "source": "Diyanet 2027 / Resmî Gazete",
    },
    {
        "date": "2027-05-18",
        "name": "Kurban Bayramı 3. Günü",
        "day_type": "PUBLIC_HOLIDAY",
        "is_half_day": False,
        "is_workday_override": False,
        "source": "Diyanet 2027 / Resmî Gazete",
    },
)


def _find_repo_root(explicit_root: Path | None = None) -> Path:
    if explicit_root is not None:
        return explicit_root
    if (REPO_ROOT / "assets").is_dir():
        return REPO_ROOT
    return BACKEND_DIR


async def seed_dev_data(
    session: AsyncSession,
    settings: Settings,
    *,
    repo_root: Path | None = None,
    admin_email: str | None = None,
    admin_password: str | None = None,
) -> dict[str, Any]:
    """Idempotently populate initial development admin, rules, aliases, calendar, and template."""
    if settings.app_env.strip().lower() == "production":
        raise RuntimeError(
            "seed_dev_data cannot run when APP_ENV=production. "
            "Use admin_auth.bootstrap for the initial admin and configure data via Admin Panel."
        )
    root = _find_repo_root(repo_root)
    assets_dir = root / "assets"
    mock_dir = assets_dir / "mock_data"
    summary: dict[str, Any] = {
        "admin_email": "",
        "rule_set_seeded": False,
        "aliases_added": 0,
        "periods_added": 0,
        "calendar_days_added": 0,
        "template_activated": False,
    }

    target_email = (admin_email or os.environ.get("SEED_ADMIN_EMAIL") or "komisyon.admin@univ.edu.tr").strip()
    target_password = admin_password or os.environ.get("SEED_ADMIN_PASSWORD") or "Admin12345!"
    admin, _ = await ensure_admin_user(
        session,
        email=target_email,
        password=target_password,
        full_name="Staj Komisyonu Yöneticisi",
    )
    summary["admin_email"] = admin.email

    # 1. Published RuleSet v3.1.0 (clean baseline without pending committee overrides)
    rules_service = RulesEngineService(session)
    published = await rules_service.get_published_rule_set()
    rule_fixture = mock_dir / "active_rule_set_v3_1.json"
    if published is None and rule_fixture.is_file():
        raw_rule = json.loads(rule_fixture.read_text(encoding="utf-8"))
        version_tag = str(raw_rule.get("version_tag") or "v3.1.0")
        existing_tag = (
            await session.execute(select(RuleSet).where(RuleSet.version_tag == version_tag))
        ).scalar_one_or_none()
        if existing_tag is None:
            cfg = dict(raw_rule["config_json"])
            cfg["period_overrides"] = []
            rs = RuleSet(
                id=str(raw_rule.get("id") or uuid.uuid4()),
                version_tag=version_tag,
                academic_year=str(raw_rule.get("academic_year") or "2026-2027"),
                config_json=cfg,
                status="PUBLISHED",
                lock_version=int(raw_rule.get("lock_version") or 1),
                effective_from=date.fromisoformat(str(raw_rule.get("effective_from") or "2026-11-24")),
                created_by=admin.email,
                approved_by="Dev Seed — Staj Komisyonu",
            )
            session.add(rs)
            await session.commit()
            summary["rule_set_seeded"] = True

    # 2. Course Aliases (mock fixture + Erciyes YZ 108 / YZ 310)
    alias_items: list[dict[str, Any]] = []
    aliases_fixture = mock_dir / "course_aliases.json"
    if aliases_fixture.is_file():
        alias_items.extend(json.loads(aliases_fixture.read_text(encoding="utf-8")))
    alias_items.extend(_EXTRA_ERCIYES_ALIASES)

    aliases_added = 0
    for item in alias_items:
        ctype = str(item["course_type"]).strip().upper()
        ccode = str(item["course_code"]).strip().upper()
        cname = str(item["course_name_alias"]).strip()
        exists_stmt = select(CourseAlias).where(
            CourseAlias.course_type == ctype,
            CourseAlias.course_code == ccode,
        )
        if (await session.execute(exists_stmt)).scalar_one_or_none() is None:
            session.add(
                CourseAlias(
                    id=str(item.get("id") or uuid.uuid4()),
                    course_type=ctype,
                    course_code=ccode,
                    course_name_alias=cname,
                    is_active=bool(item.get("is_active", True)),
                    updated_by=admin.email,
                )
            )
            aliases_added += 1
    if aliases_added:
        await session.commit()
    summary["aliases_added"] = aliases_added

    # 3. Academic Periods
    periods_fixture = mock_dir / "academic_periods.json"
    periods_added = 0
    if periods_fixture.is_file():
        for item in json.loads(periods_fixture.read_text(encoding="utf-8")):
            pid = str(item["id"]).strip()
            ay = str(item["academic_year"]).strip()
            ay_idx = int(item["academic_year_index"])
            ptype = str(item["period_type"]).strip()
            dup_stmt = select(AcademicPeriod).where(
                (AcademicPeriod.id == pid)
                | (
                    (AcademicPeriod.academic_year == ay)
                    & (AcademicPeriod.academic_year_index == ay_idx)
                    & (AcademicPeriod.period_type == ptype)
                )
            )
            if (await session.execute(dup_stmt)).scalar_one_or_none() is None:
                session.add(
                    AcademicPeriod(
                        id=pid,
                        academic_year=ay,
                        academic_year_index=ay_idx,
                        period_type=ptype,
                        start_date=date.fromisoformat(str(item["start_date"])),
                        end_date=date.fromisoformat(str(item["end_date"])),
                        internship_start_date=date.fromisoformat(str(item["internship_start_date"])),
                        internship_end_date=date.fromisoformat(str(item["internship_end_date"])),
                    )
                )
                periods_added += 1
        if periods_added:
            await session.commit()
    summary["periods_added"] = periods_added

    # 4. Calendar Days (mock fixture + verified 2027 religious/official holidays)
    calendar_items: list[dict[str, Any]] = []
    calendar_fixture = mock_dir / "calendar_days.json"
    if calendar_fixture.is_file():
        calendar_items.extend(json.loads(calendar_fixture.read_text(encoding="utf-8")))
    calendar_items.extend(_EXTRA_2027_HOLIDAYS)

    days_added = 0
    for item in calendar_items:
        day_date = date.fromisoformat(str(item["date"]))
        if (
            await session.execute(select(CalendarDay).where(CalendarDay.date == day_date))
        ).scalar_one_or_none() is None:
            session.add(
                CalendarDay(
                    id=str(item.get("id") or uuid.uuid4()),
                    date=day_date,
                    name=str(item["name"]).strip(),
                    day_type=str(item["day_type"]).strip(),
                    is_half_day=bool(item.get("is_half_day", False)),
                    is_workday_override=bool(item.get("is_workday_override", False)),
                    source=str(item.get("source") or "Dev Seed").strip(),
                )
            )
            days_added += 1
    if days_added:
        await session.commit()
    summary["calendar_days_added"] = days_added

    # 5. Active Official Erciyes Templates
    manifest_path = assets_dir / "templates" / "erciyes_templates_manifest.json"
    if manifest_path.is_file():
        template_specs: list[dict[str, Any]] = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )
    else:
        template_specs = []

    doc_service = DocumentGeneratorService(session, settings)
    templates_activated = 0
    for spec in template_specs:
        tpl_key = str(spec["template_key"]).strip()
        tpl_name = str(spec["name"]).strip()
        tpl_version = str(spec["version"]).strip()
        tpl_path = root / str(spec["file_path"])
        active_tpl_stmt = select(DocumentTemplate).where(
            DocumentTemplate.template_key == tpl_key,
            DocumentTemplate.is_active.is_(True),
            DocumentTemplate.archived_at.is_(None),
        )
        if (await session.execute(active_tpl_stmt)).scalar_one_or_none() is None and tpl_path.is_file():
            existing_tpl = (
                await session.execute(
                    select(DocumentTemplate).where(
                        DocumentTemplate.template_key == tpl_key,
                        DocumentTemplate.version == tpl_version,
                        DocumentTemplate.archived_at.is_(None),
                    )
                )
            ).scalar_one_or_none()
            if existing_tpl is None:
                existing_tpl = await doc_service.upload_template(
                    template_key=tpl_key,
                    name=tpl_name,
                    version=tpl_version,
                    filename=tpl_path.name,
                    content=tpl_path.read_bytes(),
                    admin_id=admin.email,
                )
            await doc_service.activate_template(existing_tpl.id, admin_id=admin.email)
            templates_activated += 1
            summary["template_activated"] = True

    summary["templates_activated"] = templates_activated

    # 6. Official RAG Sources & Indexed Chunks (Zero-API Erciyes SSS, İlkeler, Yönerge)
    rag_manifest_path = assets_dir / "rag_sources" / "sources_manifest.json"
    rag_sources_added = 0
    rag_chunks_indexed = 0
    if rag_manifest_path.is_file():
        rag_specs: list[dict[str, Any]] = json.loads(
            rag_manifest_path.read_text(encoding="utf-8")
        )
        sources_to_index: list[RagSource] = []
        for entry in rag_specs:
            src_id = str(entry["source_id"]).strip()
            src_path = root / str(entry["file_path"])
            if not src_path.is_file():
                continue

            existing_src = (
                await session.execute(select(RagSource).where(RagSource.id == src_id))
            ).scalar_one_or_none()
            if existing_src is None:
                raw_text = src_path.read_text(encoding="utf-8")
                published_dt = datetime.fromisoformat(
                    str(entry["published_at"]).replace("Z", "+00:00")
                )
                existing_src = RagSource(
                    id=src_id,
                    source_title=str(entry["source_title"]).strip(),
                    source_url=str(entry["source_url"]).strip(),
                    source_type=str(entry["source_type"]).strip(),
                    priority=int(entry["priority"]),
                    published_at=published_dt,
                    source_version=str(entry["source_version"]).strip(),
                    content_hash=compute_sha256(raw_text),
                    raw_content=raw_text,
                    status="ACTIVE",
                    uploaded_by=admin.email,
                )
                session.add(existing_src)
                await session.flush()
                rag_sources_added += 1

            if existing_src.archived_at is None and existing_src.status == "ACTIVE":
                active_chunks = int(
                    (
                        await session.execute(
                            select(func.count(RagDocument.id)).where(
                                RagDocument.source_id == existing_src.id,
                                RagDocument.is_active.is_(True),
                            )
                        )
                    ).scalar_one()
                    or 0
                )
                if active_chunks == 0:
                    sources_to_index.append(existing_src)

        if sources_to_index:
            rag_repo = RagRepository(session)
            embedder = build_default_embedder()
            for source in sources_to_index:
                rag_chunks_indexed += await index_single_source(rag_repo, source, embedder)
            now = datetime.now(timezone.utc)
            session.add(
                RagReindexJob(
                    status="SUCCEEDED",
                    requested_by=admin.email,
                    source_scope_json={"scope": "ALL_ACTIVE"},
                    total_items=len(sources_to_index),
                    processed_items=len(sources_to_index),
                    attempt_count=1,
                    worker_id="seed-dev-data",
                    requested_at=now,
                    started_at=now,
                    completed_at=now,
                    heartbeat_at=now,
                    result_summary={
                        "indexed_sources": len(sources_to_index),
                        "indexed_chunks": rag_chunks_indexed,
                    },
                )
            )
        if rag_sources_added or sources_to_index:
            await session.commit()

    summary["rag_sources_added"] = rag_sources_added
    summary["rag_chunks_indexed"] = rag_chunks_indexed
    return summary


async def _run_cli() -> None:
    settings = get_settings()
    session_factory = get_session_factory()
    try:
        async with session_factory() as session:
            result = await seed_dev_data(session, settings)
    finally:
        await get_engine().dispose()
    print(json.dumps(result, ensure_ascii=False))


def main() -> None:
    asyncio.run(_run_cli())


if __name__ == "__main__":
    main()
