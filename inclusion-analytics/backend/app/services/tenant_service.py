"""
Tenant service — tenant creation, user provisioning, and onboarding workflows.

Design notes:
- ``_check_password_strength`` is a pure function that raises ``ValueError``
  describing *all* policy violations in a single call.
- ``add_user`` performs email-uniqueness and role-existence checks, raising
  ``HTTPException`` with the appropriate HTTP status codes so that router code
  stays thin.
- ``onboard_tenant`` runs entirely within the caller's transaction; it does not
  commit — the caller (or the dependency-injected session middleware) commits
  after the response is prepared.
"""
from __future__ import annotations

import string
import uuid
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.password_policy import validate_password_policy
from app.models.role import Role
from app.models.tenant import Tenant
from app.models.user import User
from app.services.auth_service import hash_password

# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _check_password_strength(password: str) -> None:
    """Validate that *password* meets the minimum security policy per NIST SP 800-63B.

    Prioritizes length (at least 12 characters) and checks against breached password lists.
    """
    validate_password_policy(password, min_length=12)


# ---------------------------------------------------------------------------
# Tenant operations
# ---------------------------------------------------------------------------


async def create_tenant(name: str, domain: str, db: AsyncSession) -> Tenant:
    """Persist a new :class:`~app.models.tenant.Tenant` and return it.

    The row is flushed (but not committed) so that ``tenant.id`` is available
    for subsequent operations within the same transaction.

    Args:
        name:   Human-readable organisation name.
        domain: Unique domain identifier (e.g. ``"acme.com"``).
        db:     Active async database session owned by the caller.

    Returns:
        The newly created :class:`~app.models.tenant.Tenant` instance with its
        auto-generated ``id`` populated.
    """
    tenant = Tenant(name=name, domain=domain)
    db.add(tenant)
    await db.flush()
    return tenant


# ---------------------------------------------------------------------------
# User operations
# ---------------------------------------------------------------------------


async def add_user(
    email: str,
    password: str,
    role_name: str,
    tenant_id: uuid.UUID,
    db: AsyncSession,
) -> User:
    """Create and persist a new :class:`~app.models.user.User`.

    Performs, in order:
    1. Email uniqueness check — raises ``409 Conflict`` if the address is
       already registered.
    2. Password strength validation — raises ``422 Unprocessable Entity`` if
       the policy is not satisfied.
    3. Role resolution — raises ``404 Not Found`` if *role_name* does not
       exist in the ``roles`` table.
    4. User creation with the bcrypt-hashed password.

    Args:
        email:     The user's email address (must be globally unique).
        password:  Raw password; hashed before persistence.
        role_name: The canonical name of an existing role (e.g. ``"admin"``).
        tenant_id: UUID of the tenant this user belongs to.
        db:        Active async database session owned by the caller.

    Returns:
        The newly created :class:`~app.models.user.User` instance.

    Raises:
        :class:`fastapi.HTTPException` (409): Email already registered.
        :class:`fastapi.HTTPException` (422): Password fails strength policy.
        :class:`fastapi.HTTPException` (404): Role not found.
    """
    # 1. Email uniqueness
    existing: Optional[User] = (
        await db.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A user with email '{email}' already exists.",
        )

    # 2. Password strength
    try:
        _check_password_strength(password)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # 3. Role resolution
    role: Optional[Role] = (
        await db.execute(select(Role).where(Role.name == role_name))
    ).scalar_one_or_none()
    if role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Role '{role_name}' not found.",
        )

    # 4. Create user
    user = User(
        email=email,
        password_hash=hash_password(password),
        role_id=role.id,
        tenant_id=tenant_id,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    return user


# ---------------------------------------------------------------------------
# Onboarding workflow
# ---------------------------------------------------------------------------


async def onboard_tenant(
    name: str,
    domain: str,
    admin_email: str,
    admin_password: str,
    db: AsyncSession,
) -> tuple[Tenant, User]:
    """Create a new tenant and provision its first administrator in one shot.

    Both the tenant and admin user are created within the **caller's**
    transaction — this function does not commit.  On success the caller should
    commit; on failure the caller should roll back.

    Args:
        name:           Human-readable organisation name.
        domain:         Unique domain identifier for the tenant.
        admin_email:    Email address for the initial admin user.
        admin_password: Raw password for the initial admin user.
        db:             Active async database session owned by the caller.

    Returns:
        A 2-tuple ``(tenant, admin_user)`` with both objects already flushed
        (their ``id`` fields populated).

    Raises:
        :class:`fastapi.HTTPException`: Propagated from :func:`add_user` on
            email conflict, weak password, or missing admin role.
    """
    tenant = await create_tenant(name=name, domain=domain, db=db)
    admin_user = await add_user(
        email=admin_email,
        password=admin_password,
        role_name="admin",
        tenant_id=tenant.id,
        db=db,
    )
    return tenant, admin_user
