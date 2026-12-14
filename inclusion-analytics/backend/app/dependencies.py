"""
Reusable FastAPI Depends functions.

The canonical get_db is defined here (not in database.py) so the
test suite can override it via app.dependency_overrides[get_db].
"""
from __future__ import annotations

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import async_session
from app.config import get_settings, Settings


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yield an async database session per request.

    Commits on clean exit, rolls back on exception. This is the
    single function tests override to inject a test-scoped session.
    """
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


def get_settings_dep() -> Settings:
    """Return the cached Settings object as a FastAPI dependency."""
    return get_settings()
