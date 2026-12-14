"""Role-based access control (RBAC) dependencies for FastAPI.

Provides two factory functions that return injectable FastAPI dependencies:

* :func:`require_role`       — gate an endpoint on one or more role names.
* :func:`require_permission` — gate an endpoint on a single permission flag
                               stored in ``role_obj.permissions`` (a JSON dict).

Module-level convenience:

* ``require_admin`` — shortcut for ``require_role("admin")``.
"""
from __future__ import annotations

from typing import Callable
from fastapi import Depends, HTTPException, status

from app.middleware.jwt_auth import get_current_user
from app.models.user import User


# ---------------------------------------------------------------------------
# Role-based guard
# ---------------------------------------------------------------------------


def require_role(*allowed_roles: str) -> Callable:
    """Return a FastAPI dependency callable that enforces role membership.

    The dependency resolves the current user via :func:`get_current_user` and
    then verifies that ``user.role_obj.name`` is one of *allowed_roles*.
    """

    async def _check(user: User = Depends(get_current_user)) -> User:
        """Inner dependency — raises 403 if the role is not allowed."""
        if not user.role_obj or user.role_obj.name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    return _check


# ---------------------------------------------------------------------------
# Module-level convenience shortcuts
# ---------------------------------------------------------------------------

#: Dependency callable that restricts access to users whose role name is ``"admin"``.
require_admin = require_role("admin")


# ---------------------------------------------------------------------------
# Fine-grained permission guard
# ---------------------------------------------------------------------------


def require_permission(permission: str) -> Callable:
    """Return a FastAPI dependency callable that enforces a single permission flag.

    Permissions are stored as a JSON dict on the ``Role`` model.
    """

    async def _check(user: User = Depends(get_current_user)) -> User:
        """Inner dependency — raises 403 if the permission flag is not True."""
        permissions: dict = user.role_obj.permissions if user.role_obj else {}
        if not permissions or permissions.get(permission) is not True:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    return _check
