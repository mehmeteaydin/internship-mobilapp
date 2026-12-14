from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings  # noqa: E402
from app.core.db_models import Base, RagBase  # noqa: E402
from app.modules.academic_calendar.models import AcademicPeriod, CalendarDay  # noqa: E402
from app.modules.admin_auth.models import AdminUser  # noqa: E402
from app.modules.doc_generator.models import DocumentTemplate  # noqa: E402
from app.modules.rules_engine.models import CourseAlias, RuleSet  # noqa: E402
from scripts.seed_dev_data import seed_dev_data  # noqa: E402


@pytest.mark.asyncio
async def test_seed_dev_data_populates_and_is_idempotent(tmp_path: Path) -> None:
    db_file = tmp_path / "seed_test.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.run_sync(RagBase.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    settings = Settings(
        database_url=f"sqlite+aiosqlite:///{db_file}",
        templates_storage_dir=str(tmp_path / "templates"),
        hmac_keys_json=json.dumps({"v1": "seed-test-hmac-secret-key-min-32-bytes!"}),
    )

    try:
        async with session_factory() as session:
            first = await seed_dev_data(
                session,
                settings,
                repo_root=REPO_ROOT,
                admin_email="seed.admin@erciyes.edu.tr",
                admin_password="StrongSeedPassword123!",
            )

        assert first["admin_email"] == "seed.admin@erciyes.edu.tr"
        assert first["rule_set_seeded"] is True
        assert first["aliases_added"] >= 6
        assert first["periods_added"] == 9
        assert first["calendar_days_added"] == 8
        assert first["template_activated"] is True
        assert first["templates_activated"] == 15

        # Second invocation must be strictly idempotent
        async with session_factory() as session:
            second = await seed_dev_data(
                session,
                settings,
                repo_root=REPO_ROOT,
                admin_email="seed.admin@erciyes.edu.tr",
                admin_password="StrongSeedPassword123!",
            )

        assert second["rule_set_seeded"] is False
        assert second["aliases_added"] == 0
        assert second["periods_added"] == 0
        assert second["calendar_days_added"] == 0
        assert second["template_activated"] is False
        assert second["templates_activated"] == 0

        async with session_factory() as session:
            admin_cnt = (await session.execute(select(func.count(AdminUser.id)))).scalar_one()
            rs_cnt = (await session.execute(select(func.count(RuleSet.id)))).scalar_one()
            alias_cnt = (await session.execute(select(func.count(CourseAlias.id)))).scalar_one()
            period_cnt = (await session.execute(select(func.count(AcademicPeriod.id)))).scalar_one()
            day_cnt = (await session.execute(select(func.count(CalendarDay.id)))).scalar_one()
            tpl_cnt = (await session.execute(select(func.count(DocumentTemplate.id)))).scalar_one()
            yz108 = (
                await session.execute(select(CourseAlias).where(CourseAlias.course_code == "YZ 108"))
            ).scalar_one_or_none()

        assert admin_cnt == 1
        assert rs_cnt == 1
        assert alias_cnt >= 6
        assert period_cnt == 9
        assert day_cnt == 8
        assert tpl_cnt == 15
        assert yz108 is not None and yz108.course_type == "ISG1"
    finally:
        await engine.dispose()


def test_settings_loads_comma_separated_cors_origins_from_dotenv(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    loaded = Settings(_env_file=env_file)
    assert loaded.cors_origins == ["http://localhost:5173", "http://127.0.0.1:5173"]
