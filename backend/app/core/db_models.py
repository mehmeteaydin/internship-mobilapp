"""Import all ORM models so Alembic and tests see complete SQLAlchemy metadata."""

from app.core.database import Base
from app.modules.academic_calendar.models import AcademicPeriod, CalendarDay
from app.modules.admin_auth.models import AdminRefreshSession, AdminUser, AuditLog
from app.modules.doc_generator.models import DocumentTemplate
from app.modules.rag_assistant.models import RagBase, RagDocument, RagReindexJob, RagSource
from app.modules.rules_engine.models import CourseAlias, RuleSet

__all__ = [
    "Base",
    "RagBase",
    "AdminUser",
    "AdminRefreshSession",
    "AuditLog",
    "RuleSet",
    "CourseAlias",
    "AcademicPeriod",
    "CalendarDay",
    "DocumentTemplate",
    "RagSource",
    "RagDocument",
    "RagReindexJob",
]
