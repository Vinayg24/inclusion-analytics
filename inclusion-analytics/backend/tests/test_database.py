"""
Tests for the database layer:
1. DB connection is reachable.
2. All expected tables are created.
3. users.email unique constraint rejects duplicates.
"""
from __future__ import annotations

import uuid
import pytest
from sqlalchemy import text, inspect
from sqlalchemy.ext.asyncio import AsyncSession, AsyncEngine
from sqlalchemy.exc import IntegrityError


# ── 1. Connection test ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_db_connection(db_session: AsyncSession) -> None:
    """SELECT 1 must succeed — proves we have a live DB connection."""
    result = await db_session.execute(text("SELECT 1"))
    value = result.scalar_one()
    assert value == 1, "Expected scalar 1 from SELECT 1"


# ── 2. Tables created test ────────────────────────────────────────────────

EXPECTED_TABLES = {
    "tenants",
    "roles",
    "users",
    "sessions",
    "datasets",
    "employees",
    "audit_log",
}


@pytest.mark.asyncio
async def test_tables_exist(db_engine: AsyncEngine) -> None:
    """All expected domain tables must be present in the database."""
    def _get_table_names(conn):
        inspector = inspect(conn)
        schema = "public" if conn.dialect.name == "postgresql" else None
        return set(inspector.get_table_names(schema=schema))

    async with db_engine.connect() as conn:
        tables = await conn.run_sync(_get_table_names)

    missing = EXPECTED_TABLES - tables
    assert not missing, f"Missing tables: {missing}"


# ── 3. Email unique constraint ────────────────────────────────────────────

@pytest.mark.asyncio
async def test_email_unique_constraint(db_session: AsyncSession) -> None:
    """
    Inserting two users with the same email must raise IntegrityError
    (unique constraint violation).
    """
    from app.models.tenant import Tenant
    from app.models.role import Role
    from app.models.user import User

    # Create a tenant
    tenant = Tenant(id=uuid.uuid4(), name="Test Corp", domain=f"test-{uuid.uuid4().hex}.com")
    db_session.add(tenant)
    await db_session.flush()

    # Create a role
    role = Role(
        id=uuid.uuid4(),
        name=f"testrole-{uuid.uuid4().hex}",
        permissions={"can_upload": False},
    )
    db_session.add(role)
    await db_session.flush()

    shared_email = f"duplicate-{uuid.uuid4().hex}@example.com"

    user_a = User(
        id=uuid.uuid4(),
        email=shared_email,
        password_hash="hashed_pw_a",
        role_id=role.id,
        tenant_id=tenant.id,
    )
    db_session.add(user_a)
    await db_session.flush()

    user_b = User(
        id=uuid.uuid4(),
        email=shared_email,  # <-- same email: should violate UNIQUE constraint
        password_hash="hashed_pw_b",
        role_id=role.id,
        tenant_id=tenant.id,
    )
    db_session.add(user_b)

    with pytest.raises(IntegrityError, match="(?i)unique"):
        await db_session.flush()


# ── 4. Health endpoint unit test ──────────────────────────────────────────

@pytest.mark.asyncio
async def test_health_endpoint_structure() -> None:
    """
    The /health endpoint returns the expected JSON structure.
    Uses httpx.AsyncClient so no live server is required.
    """
    from httpx import AsyncClient, ASGITransport
    from app.main import app

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert "status" in body
    assert "version" in body
    assert "services" in body
    assert isinstance(body["services"], list)

