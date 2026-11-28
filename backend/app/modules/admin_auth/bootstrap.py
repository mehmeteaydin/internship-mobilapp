from __future__ import annotations

import asyncio
import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session_factory
from app.modules.admin_auth.models import AdminUser
from app.modules.admin_auth.security import hash_password


async def ensure_admin_user(
    db: AsyncSession,
    *,
    email: str,
    password: str,
    full_name: str | None = None,
) -> tuple[AdminUser, bool]:
    """Idempotently create an active ADMIN user if the normalized email does not exist."""
    normalized_email = email.strip().lower()
    stmt = select(AdminUser).where(AdminUser.email == normalized_email)
    existing = (await db.execute(stmt)).scalar_one_or_none()
    if existing is not None:
        return existing, False

    user = AdminUser(
        email=normalized_email,
        full_name=full_name,
        password_hash=hash_password(password),
        role="ADMIN",
        is_active=True,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user, True


async def _main() -> None:
    email = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip()
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
    full_name = os.getenv("BOOTSTRAP_ADMIN_NAME", "").strip() or None
    if not email or not password:
        raise SystemExit(
            "BOOTSTRAP_ADMIN_EMAIL ve BOOTSTRAP_ADMIN_PASSWORD ortam değişkenleri zorunludur."
        )

    factory = get_session_factory()
    async with factory() as session:
        user, created = await ensure_admin_user(
            session,
            email=email,
            password=password,
            full_name=full_name,
        )
        state = "created" if created else "already_exists"
        print(f"Admin bootstrap {state}: id={user.id} email={user.email}")


if __name__ == "__main__":
    asyncio.run(_main())
