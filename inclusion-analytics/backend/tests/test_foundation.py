"""
Foundation tests:
- Database connectivity & health endpoint
- Seed script idempotency (runs twice safely)
- Standardized global error response format
"""
from __future__ import annotations

from httpx import AsyncClient
import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.employee import Employee
from app.models.tenant import Tenant
from app.models.user import User
from scripts.seed import seed


@pytest.mark.asyncio
async def test_health_check_endpoint(async_client: AsyncClient) -> None:
    """GET /health verifies connectivity and returns structured service status."""
    res = await async_client.get("/health")
    assert res.status_code == 200
    data = res.json()

    assert data["status"] in ("ok", "degraded")
    assert "version" in data
    assert "services" in data
    service_names = [s["service"] for s in data["services"]]
    assert "postgresql" in service_names


@pytest.mark.asyncio
async def test_seed_script_idempotency(db_session: AsyncSession) -> None:
    """
    Executing seed() twice must succeed without throwing unique constraint
    or duplicate key errors, and preserve employee count.
    """
    # 1. First execution
    await seed(db_session)

    stmt = select(Tenant).where(Tenant.domain == "demo.com")
    demo_tenant = (await db_session.execute(stmt)).scalar_one_or_none()
    assert demo_tenant is not None

    count_stmt = select(func.count()).select_from(Employee).where(
        Employee.tenant_id == demo_tenant.id
    )
    first_count = (await db_session.execute(count_stmt)).scalar() or 0
    assert first_count >= 1500

    # 2. Second execution (must not fail or duplicate rows)
    await seed(db_session)

    second_count = (await db_session.execute(count_stmt)).scalar() or 0
    assert second_count == first_count, "Employee count must remain identical after second seed run"

    # Verify users exist
    admin = (
        await db_session.execute(select(User).where(User.email == "admin@demo.com"))
    ).scalar_one_or_none()
    assert admin is not None
    assert admin.tenant_id == demo_tenant.id


@pytest.mark.asyncio
async def test_error_format_404_not_found(async_client: AsyncClient) -> None:
    """Non-existent route returns standardized error envelope."""
    res = await async_client.get("/non-existent-endpoint-abc")
    assert res.status_code == 404
    body = res.json()

    assert "error" in body
    assert body["error"]["code"] == "NOT_FOUND"
    assert "message" in body["error"]
    assert "Not Found" in body["error"]["message"]


@pytest.mark.asyncio
async def test_error_format_422_validation_error(async_client: AsyncClient) -> None:
    """Malformed request payload returns standardized validation error envelope."""
    # Sending invalid email format to /tenants
    res = await async_client.post(
        "/tenants",
        json={
            "name": "Invalid Org",
            "domain": "invalid.org",
            "admin_email": "not-an-email",
            "admin_password": "Short",  # < 8 chars
        },
    )
    assert res.status_code == 422
    body = res.json()

    assert "error" in body
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "details" in body["error"]
    assert isinstance(body["error"]["details"], list)
    fields = [d["field"] for d in body["error"]["details"]]
    assert any("admin_email" in f or "admin_password" in f for f in fields)


@pytest.mark.asyncio
async def test_error_format_401_unauthorized(async_client: AsyncClient) -> None:
    """Unauthorized request returns standardized 401 error envelope."""
    res = await async_client.post(
        "/auth/login",
        json={"email": "wrong@nobody.com", "password": "BadPassword123!"},
    )
    assert res.status_code == 401
    body = res.json()

    assert "error" in body
    assert body["error"]["code"] == "UNAUTHORIZED"
    assert body["error"]["message"] == "Invalid credentials"

