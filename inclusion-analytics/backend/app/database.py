"""
Async SQLAlchemy 2.x engine, session factory, and declarative base.

Usage:
    async with async_session() as session:
        result = await session.execute(select(User))
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, MappedColumn
from sqlalchemy import MetaData

from app.config import get_settings

settings = get_settings()

# ── Naming convention for Alembic auto-migration constraint names ──────────
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    metadata = metadata


# ── Engine ────────────────────────────────────────────────────────────────
engine_kwargs = {
    "echo": settings.debug,
    "future": True,
}
if "sqlite" not in settings.database_url:
    engine_kwargs.update(
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=settings.db_pool_pre_ping,
        pool_recycle=300,  # Recycle connections every 5 minutes to prevent stale sockets
        pool_timeout=30.0,  # Max wait time for connection acquisition from pool
    )
else:
    engine_kwargs.update(
        connect_args={"check_same_thread": False},
    )

engine = create_async_engine(settings.async_database_url, **engine_kwargs)

# ── Session factory ───────────────────────────────────────────────────────
async_session: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_db() -> AsyncSession:
    """
    FastAPI dependency that yields an async DB session and
    handles commit / rollback automatically.
    """
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise

