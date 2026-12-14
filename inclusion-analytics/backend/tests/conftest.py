"""
Shared pytest configuration and fixtures for the inclusion analytics backend.

Provides:
- event_loop (session scope)
- db_engine (session scope): creates tables, drops on exit
- seeded_roles (session scope): seeds 'admin' and 'viewer' roles
- db_session (function scope): per-test async session
- async_client (function scope): httpx.AsyncClient with get_db dependency overridden
"""
from __future__ import annotations

import asyncio
import os
import sys

# Ensure repository root is on sys.path so 'ml' module is discoverable
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
from typing import AsyncGenerator
import uuid

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.limiter import limiter
from app.database import Base
from app.dependencies import get_db
from app.main import app as fastapi_app
import app.models  # noqa: F401 — register all ORM models
from app.models.role import Role

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "sqlite+aiosqlite:///:memory:",
).strip()


@pytest_asyncio.fixture(scope="function")
async def db_engine() -> AsyncGenerator[AsyncEngine, None]:
    """Create all tables at the start of each test, drop them at the end."""
    engine_kwargs: dict = {"echo": False, "future": True}
    if "sqlite" in TEST_DATABASE_URL:
        engine_kwargs.update(
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    engine = create_async_engine(TEST_DATABASE_URL, **engine_kwargs)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def seeded_roles(db_engine: AsyncEngine) -> dict[str, uuid.UUID]:
    """Ensure baseline roles (admin, viewer) exist in the database."""
    factory = async_sessionmaker(
        bind=db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    role_ids: dict[str, uuid.UUID] = {}
    async with factory() as session:
        roles_data = [
            (
                "admin",
                {
                    "can_upload": True,
                    "can_view_analytics": True,
                    "can_manage_users": True,
                    "can_view_shap": True,
                },
            ),
            (
                "viewer",
                {
                    "can_upload": False,
                    "can_view_analytics": True,
                    "can_manage_users": False,
                    "can_view_shap": False,
                },
            ),
        ]
        for role_name, perms in roles_data:
            stmt = select(Role).where(Role.name == role_name)
            res = await session.execute(stmt)
            role = res.scalar_one_or_none()
            if role is None:
                new_id = uuid.uuid4()
                role = Role(id=new_id, name=role_name, permissions=perms)
                session.add(role)
                role_ids[role_name] = new_id
            else:
                role_ids[role_name] = role.id

        await session.commit()
    return role_ids


@pytest_asyncio.fixture
async def db_session(db_engine: AsyncEngine) -> AsyncGenerator[AsyncSession, None]:
    """Per-test transactional session."""
    factory = async_sessionmaker(
        bind=db_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )
    async with factory() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def async_client(
    db_session: AsyncSession,
    seeded_roles: dict[str, uuid.UUID],
) -> AsyncGenerator[AsyncClient, None]:
    """
    Test client targeting the FastAPI application with `get_db`
    overridden to yield the per-test `db_session`.
    """
    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    fastapi_app.dependency_overrides[get_db] = _override_get_db
    prev_limiter_enabled = limiter.enabled
    limiter.enabled = False

    async with AsyncClient(
        transport=ASGITransport(app=fastapi_app),
        base_url="http://test",
    ) as client:
        yield client

    limiter.enabled = prev_limiter_enabled
    fastapi_app.dependency_overrides.clear()
