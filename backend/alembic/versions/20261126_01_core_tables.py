"""Create core backend tables (admin auth, audit logs, rule sets, course aliases, calendar, templates).

Revision ID: 20261126_01_core
Revises:
Create Date: 2026-11-26 23:00:00
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "20261126_01_core"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    is_pg = bind.dialect.name == "postgresql"
    json_type = postgresql.JSONB(astext_type=sa.Text()) if is_pg else sa.JSON()

    op.create_table(
        "admin_users",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False, server_default="ADMIN"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("email", name="uq_admin_users_email"),
    )
    op.create_index("ix_admin_users_email", "admin_users", ["email"], unique=True)

    op.create_table(
        "admin_refresh_sessions",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column(
            "admin_user_id",
            sa.String(length=64),
            sa.ForeignKey("admin_users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("family_id", sa.String(length=64), nullable=False),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "replaced_by_id",
            sa.String(length=64),
            sa.ForeignKey("admin_refresh_sessions.id"),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_admin_refresh_sessions_admin_user_id",
        "admin_refresh_sessions",
        ["admin_user_id"],
    )
    op.create_index(
        "ix_admin_refresh_sessions_token_hash",
        "admin_refresh_sessions",
        ["token_hash"],
        unique=True,
    )
    op.create_index(
        "ix_admin_refresh_sessions_family_id",
        "admin_refresh_sessions",
        ["family_id"],
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("admin_id", sa.String(length=128), nullable=False),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_id", sa.String(length=128), nullable=False),
        sa.Column("payload_summary", json_type, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_audit_logs_admin_id", "audit_logs", ["admin_id"])
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"])
    op.create_index("ix_audit_logs_entity_type", "audit_logs", ["entity_type"])
    op.create_index("ix_audit_logs_entity_id", "audit_logs", ["entity_id"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    op.create_table(
        "rule_sets",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("version_tag", sa.String(length=64), nullable=False),
        sa.Column("academic_year", sa.String(length=32), nullable=False),
        sa.Column("config_json", json_type, nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="DRAFT"),
        sa.Column("lock_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_until", sa.Date(), nullable=True),
        sa.Column("created_by", sa.String(length=128), nullable=False),
        sa.Column("approved_by", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("version_tag", name="uq_rule_sets_version_tag"),
    )
    op.create_index("ix_rule_sets_academic_year", "rule_sets", ["academic_year"])
    op.create_index("ix_rule_sets_status", "rule_sets", ["status"])
    op.create_index(
        "uq_rule_sets_single_published",
        "rule_sets",
        ["status"],
        unique=True,
        postgresql_where=sa.text("status = 'PUBLISHED'"),
        sqlite_where=sa.text("status = 'PUBLISHED'"),
    )

    op.create_table(
        "course_aliases",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("course_type", sa.String(length=16), nullable=False),
        sa.Column("course_code", sa.String(length=64), nullable=False),
        sa.Column("course_name_alias", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("updated_by", sa.String(length=128), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("course_type", "course_code", name="uq_course_aliases_type_code"),
    )
    op.create_index("ix_course_aliases_course_type", "course_aliases", ["course_type"])
    op.create_index("ix_course_aliases_course_code", "course_aliases", ["course_code"])

    op.create_table(
        "academic_periods",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("academic_year", sa.String(length=32), nullable=False),
        sa.Column("academic_year_index", sa.Integer(), nullable=False),
        sa.Column("period_type", sa.String(length=16), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("internship_start_date", sa.Date(), nullable=False),
        sa.Column("internship_end_date", sa.Date(), nullable=False),
        sa.UniqueConstraint(
            "academic_year",
            "academic_year_index",
            "period_type",
            name="uq_academic_periods_year_idx_type",
        ),
    )
    op.create_index("ix_academic_periods_academic_year", "academic_periods", ["academic_year"])

    op.create_table(
        "calendar_days",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("day_type", sa.String(length=64), nullable=False),
        sa.Column("is_half_day", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_workday_override", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("source", sa.String(length=255), nullable=False),
        sa.UniqueConstraint("date", name="uq_calendar_days_date"),
    )
    op.create_index("ix_calendar_days_date", "calendar_days", ["date"], unique=True)

    op.create_table(
        "document_templates",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("template_key", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("version", sa.String(length=64), nullable=False),
        sa.Column("file_path", sa.String(length=512), nullable=False),
        sa.Column("checksum", sa.String(length=128), nullable=False),
        sa.Column("placeholders_json", json_type, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("uploaded_by", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("template_key", "version", name="uq_document_templates_key_version"),
    )
    op.create_index("ix_document_templates_template_key", "document_templates", ["template_key"])
    op.create_index(
        "uq_document_templates_active_key",
        "document_templates",
        ["template_key"],
        unique=True,
        postgresql_where=sa.text("is_active = TRUE AND archived_at IS NULL"),
        sqlite_where=sa.text("is_active = 1 AND archived_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_document_templates_active_key", table_name="document_templates")
    op.drop_index("ix_document_templates_template_key", table_name="document_templates")
    op.drop_table("document_templates")

    op.drop_index("ix_calendar_days_date", table_name="calendar_days")
    op.drop_table("calendar_days")

    op.drop_index("ix_academic_periods_academic_year", table_name="academic_periods")
    op.drop_table("academic_periods")

    op.drop_index("ix_course_aliases_course_code", table_name="course_aliases")
    op.drop_index("ix_course_aliases_course_type", table_name="course_aliases")
    op.drop_table("course_aliases")

    op.drop_index("uq_rule_sets_single_published", table_name="rule_sets")
    op.drop_index("ix_rule_sets_status", table_name="rule_sets")
    op.drop_index("ix_rule_sets_academic_year", table_name="rule_sets")
    op.drop_table("rule_sets")

    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_entity_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_entity_type", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_index("ix_audit_logs_admin_id", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_admin_refresh_sessions_family_id", table_name="admin_refresh_sessions")
    op.drop_index("ix_admin_refresh_sessions_token_hash", table_name="admin_refresh_sessions")
    op.drop_index("ix_admin_refresh_sessions_admin_user_id", table_name="admin_refresh_sessions")
    op.drop_table("admin_refresh_sessions")

    op.drop_index("ix_admin_users_email", table_name="admin_users")
    op.drop_table("admin_users")
