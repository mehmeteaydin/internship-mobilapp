from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, JsonDictType, utcnow


class RuleSet(Base):
    __tablename__ = "rule_sets"
    __table_args__ = (
        Index(
            "uq_rule_sets_single_published",
            "status",
            unique=True,
            postgresql_where=text("status = 'PUBLISHED'"),
            sqlite_where=text("status = 'PUBLISHED'"),
        ),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    version_tag: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    academic_year: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    config_json: Mapped[dict[str, Any]] = mapped_column(JsonDictType, nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False, default="DRAFT")
    lock_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_by: Mapped[str] = mapped_column(String(128), nullable=False)
    approved_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)


class CourseAlias(Base):
    __tablename__ = "course_aliases"
    __table_args__ = (
        UniqueConstraint("course_type", "course_code", name="uq_course_aliases_type_code"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    course_type: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    course_code: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    course_name_alias: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    updated_by: Mapped[str] = mapped_column(String(128), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
    )
