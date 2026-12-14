"""JWT authentication dependency for FastAPI.

Provides:
  - ``get_current_user``        — decode the Bearer JWT, load the User from DB.
  - ``get_current_active_user`` — thin wrapper; hook for future deactivation logic.
  - ``get_tenant_scoped_query`` — SQLAlchemy select helper that injects a
                                  tenant_id WHERE clause for row-level isolation.
"""
from __future__ import annotations

from uuid import UUID
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.dependencies import get_db
from app.models.role import Role  # noqa: F401 — imported for selectinload resolution
from app.models.user import User

# ---------------------------------------------------------------------------
# Module-level singletons
# ---------------------------------------------------------------------------

bearer = HTTPBearer(auto_error=False)


# ---------------------------------------------------------------------------
# Core authentication dependency
# ---------------------------------------------------------------------------


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Decode the JWT (Bearer or httpOnly cookie) and return the authenticated User."""
    settings = get_settings()

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token: Optional[str] = None
    is_cookie_auth = False

    # 1. Check Authorization header
    if credentials and credentials.credentials:
        token = credentials.credentials
    # 2. Check httpOnly access_token cookie
    elif "access_token" in request.cookies:
        token = request.cookies.get("access_token")
        is_cookie_auth = True

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # ── CSRF Check for Cookie-Authenticated State-Changing Requests ────────
    if is_cookie_auth and request.method in ("POST", "PUT", "DELETE", "PATCH"):
        origin = request.headers.get("origin")
        referer = request.headers.get("referer")
        csrf_header = request.headers.get("x-csrf-token")
        csrf_cookie = request.cookies.get("csrf_token")

        origin_valid = False
        if origin:
            origin_valid = origin in settings.cors_origins
        elif referer:
            origin_valid = any(referer.startswith(o) for o in settings.cors_origins)

        token_valid = bool(csrf_header and csrf_cookie and csrf_header == csrf_cookie)

        if not (origin_valid or token_valid):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF validation failed for cookie-authenticated request.",
            )

    # ── 1. Decode & verify signature / expiry ──────────────────────────────
    try:
        payload: dict = jwt.decode(
            token,
            settings.secret_key,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
    except JWTError:
        raise credentials_exception

    # ── 2. Validate required claims ────────────────────────────────────────
    if payload.get("type") != "access":
        raise credentials_exception

    # Validate audience if present in token
    if "aud" in payload and payload.get("aud") != "inclusion-analytics-api":
        raise credentials_exception

    sub: str | None = payload.get("sub")
    if sub is None:
        raise credentials_exception

    try:
        user_id = UUID(sub)
    except ValueError:
        raise credentials_exception

    # ── 3. Load user (with role) from DB ───────────────────────────────────
    result = await db.execute(
        select(User)
        .options(selectinload(User.role_obj))
        .where(User.id == user_id)
    )
    user: User | None = result.scalar_one_or_none()

    # ── 4. Existence + activation check ───────────────────────────────────
    if user is None or not user.is_active:
        raise credentials_exception

    # ── 5. Set PostgreSQL RLS tenant context ──────────────────────────────
    try:
        bind = db.bind
        if bind and bind.dialect.name == "postgresql":
            await db.execute(text(f"SET LOCAL app.tenant_id = '{user.tenant_id}'"))
    except Exception:
        pass

    return user

    # ── 4. Existence + activation check ───────────────────────────────────
    if user is None or not user.is_active:
        raise credentials_exception

    return user


# ---------------------------------------------------------------------------
# Convenience wrapper
# ---------------------------------------------------------------------------


async def get_current_active_user(
    user: User = Depends(get_current_user),
) -> User:
    """Return the current active user.

    This is a thin pass-through today.  It exists as a stable dependency
    symbol so callers can be switched to richer deactivation / suspension
    logic in the future without changing their import paths.

    Parameters
    ----------
    user:
        Injected by :func:`get_current_user`.

    Returns
    -------
    User
        The authenticated, active user.
    """
    return user


# ---------------------------------------------------------------------------
# Tenant-isolation query helper
# ---------------------------------------------------------------------------


def get_tenant_scoped_query(model, tenant_id: UUID):
    """Return a SQLAlchemy ``Select`` statement pre-filtered to a single tenant.

    Use this helper instead of bare ``select(Model)`` wherever you need
    row-level tenant isolation.

    Parameters
    ----------
    model:
        Any SQLAlchemy ORM model that has a ``tenant_id`` column.
    tenant_id:
        The UUID of the tenant whose rows should be visible.

    Returns
    -------
    sqlalchemy.sql.selectable.Select
        A select statement with a ``WHERE model.tenant_id = :tenant_id``
        clause already applied.

    Examples
    --------
    >>> stmt = get_tenant_scoped_query(Employee, current_user.tenant_id)
    >>> result = await db.execute(stmt)
    >>> employees = result.scalars().all()
    """
    return select(model).where(model.tenant_id == tenant_id)
