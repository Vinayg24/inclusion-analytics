"""
Tenant router — institution onboarding and management.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.middleware.rbac import require_admin
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.auth import UserResponse
from app.schemas.tenant import (
    OnboardResponse,
    TenantCreateRequest,
    TenantResponse,
    TenantUpdateRequest,
)
from app.services.audit_service import (
    ACTION_TENANT_CREATED,
    ACTION_TENANT_UPDATED,
    ACTION_TENANT_VIEWED,
    log_audit_event,
)
from app.services.tenant_service import onboard_tenant

router = APIRouter(prefix="/tenants", tags=["tenants"])


def _get_client_ip(request: Request) -> Optional[str]:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


@router.post(
    "",
    response_model=OnboardResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Onboard new tenant institution with initial administrator",
)
async def create_tenant_onboard(
    payload: TenantCreateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> OnboardResponse:
    """
    Onboard a new tenant institution and provision its primary admin user.
    Executes atomically within a single transaction.
    """
    client_ip = _get_client_ip(request)

    # Pre-check domain uniqueness
    existing = (
        await db.execute(select(Tenant).where(Tenant.domain == payload.domain))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A tenant with domain '{payload.domain}' already exists.",
        )

    tenant, admin_user = await onboard_tenant(
        name=payload.name,
        domain=payload.domain,
        admin_email=payload.admin_email,
        admin_password=payload.admin_password,
        db=db,
    )

    # Ensure role_obj is loaded for UserResponse serialization
    result = await db.execute(
        select(User).options(selectinload(User.role_obj)).where(User.id == admin_user.id)
    )
    admin_user = result.scalar_one()

    await log_audit_event(
        action=ACTION_TENANT_CREATED,
        db=db,
        tenant_id=tenant.id,
        user_id=admin_user.id,
        resource=f"tenants/{tenant.id}",
        ip_address=client_ip,
    )

    return OnboardResponse(
        tenant=TenantResponse.model_validate(tenant),
        admin_user=UserResponse.model_validate(admin_user),
    )


@router.get(
    "/me",
    response_model=TenantResponse,
    summary="Get current user's tenant institution",
)
async def get_current_tenant(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TenantResponse:
    """Return the institution profile of the authenticated caller."""
    tenant = (
        await db.execute(select(Tenant).where(Tenant.id == user.tenant_id))
    ).scalar_one_or_none()
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant institution not found.",
        )
    await log_audit_event(
        action=ACTION_TENANT_VIEWED,
        db=db,
        tenant_id=user.tenant_id,
        user_id=user.id,
        resource=f"tenants/{tenant.id}",
    )
    return TenantResponse.model_validate(tenant)


@router.put(
    "/me",
    response_model=TenantResponse,
    summary="Update current tenant institution details (admin only)",
)
async def update_current_tenant(
    payload: TenantUpdateRequest,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> TenantResponse:
    """Update institution details (name, domain) for the caller's tenant."""
    client_ip = _get_client_ip(request)

    tenant = (
        await db.execute(select(Tenant).where(Tenant.id == admin_user.tenant_id))
    ).scalar_one_or_none()
    if not tenant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant institution not found.",
        )

    if payload.domain and payload.domain != tenant.domain:
        existing = (
            await db.execute(
                select(Tenant).where(
                    Tenant.domain == payload.domain,
                    Tenant.id != tenant.id,
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"A tenant with domain '{payload.domain}' already exists.",
            )
        tenant.domain = payload.domain

    if payload.name:
        tenant.name = payload.name

    if payload.assistant_enabled is not None:
        new_settings = dict(tenant.settings or {})
        new_settings["assistant_enabled"] = payload.assistant_enabled
        tenant.settings = new_settings

    await log_audit_event(
        action=ACTION_TENANT_UPDATED,
        db=db,
        tenant_id=tenant.id,
        user_id=admin_user.id,
        resource=f"tenants/{tenant.id}",
        ip_address=client_ip,
    )

    await db.commit()
    await db.refresh(tenant)
    return TenantResponse.model_validate(tenant)
