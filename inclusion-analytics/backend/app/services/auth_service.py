"""
Authentication service — password hashing, JWT creation/validation, and user
credential verification.

Design notes:
- Passwords are hashed with bcrypt via passlib; the work factor is chosen for
  security while remaining fast enough for interactive login.
- Access tokens are short-lived (15 min) JWTs signed with HS256.
- Refresh tokens are opaque random strings; only their SHA-256 digest is
  persisted so a database breach cannot replay them.
- ``validate_user`` never raises on bad credentials — it returns ``None`` and
  lets the caller decide how to respond, preventing timing-oracle attacks via
  exception type.
"""
from __future__ import annotations

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt

# Compatibility patch for bcrypt >= 4.1 with passlib
if not hasattr(bcrypt, "__about__"):
    class _BcryptAbout:
        __version__ = getattr(bcrypt, "__version__", "4.0.1")
    bcrypt.__about__ = _BcryptAbout()

from jose import jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.models.user import User

# ---------------------------------------------------------------------------
# Password hashing context
# ---------------------------------------------------------------------------

PWD_CTX = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)

# Precomputed valid bcrypt hash used to equalize execution timing when email does not exist
DUMMY_BCRYPT_HASH = "$2b$12$e86g/vQ1zB6N7E1fJ6q8gO8U7D3G1H5J9K0L1M2N3O4P5Q6R7S8T9"

# ---------------------------------------------------------------------------
# Public helpers
# ---------------------------------------------------------------------------


def hash_password(plain: str) -> str:
    """Return a bcrypt hash of *plain*.

    Args:
        plain: The raw, unhashed password string.

    Returns:
        A bcrypt hash string suitable for storage.
    """
    return PWD_CTX.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Return ``True`` if *plain* matches *hashed*.

    Args:
        plain:  The raw password supplied by the caller.
        hashed: The stored bcrypt hash.

    Returns:
        ``True`` on a match, ``False`` otherwise.
    """
    return PWD_CTX.verify(plain, hashed)


# ---------------------------------------------------------------------------
# JWT helpers
# ---------------------------------------------------------------------------


def _create_token(data: dict, expires_delta: timedelta) -> str:
    """Encode *data* as a signed JWT that expires after *expires_delta*."""
    settings = get_settings()
    payload = data.copy()
    now_utc = datetime.now(tz=timezone.utc)
    payload["iat"] = now_utc
    payload["exp"] = now_utc + expires_delta
    payload["iss"] = "inclusion-analytics"
    payload["aud"] = "inclusion-analytics-api"
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def create_access_token(
    user_id: uuid.UUID,
    tenant_id: uuid.UUID,
    role_name: str,
) -> str:
    """Create a 15-minute access JWT for *user_id*.

    Payload::

        {
            "sub": "<user_id>",
            "tenant_id": "<tenant_id>",
            "role": "<role_name>",
            "type": "access",
            "exp": <unix-ts>,
        }

    Args:
        user_id:   UUID of the authenticated user.
        tenant_id: UUID of the user's tenant.
        role_name: Canonical role name string (e.g. ``"admin"``).

    Returns:
        A signed JWT string.
    """
    payload = {
        "sub": str(user_id),
        "tenant_id": str(tenant_id),
        "role": role_name,
        "type": "access",
    }
    return _create_token(payload, expires_delta=timedelta(minutes=15))


def create_refresh_token() -> tuple[str, str]:
    """Generate a cryptographically random refresh token.

    The raw token is returned to the client; only the SHA-256 digest should be
    persisted in the database so that a database compromise does not expose
    usable refresh tokens.

    Returns:
        A 2-tuple ``(raw_token, hashed_token)`` where:
        - ``raw_token``    is a 64-byte URL-safe base64 string — send to client.
        - ``hashed_token`` is the hex-encoded SHA-256 digest — store in DB.
    """
    raw_token: str = secrets.token_urlsafe(64)
    hashed_token: str = hashlib.sha256(raw_token.encode()).hexdigest()
    return raw_token, hashed_token


# ---------------------------------------------------------------------------
# Credential validation
# ---------------------------------------------------------------------------


async def validate_user(
    email: str,
    password: str,
    db: AsyncSession,
) -> Optional[User]:
    """Look up a user by *email* and verify *password* with constant-time defense."""
    settings = get_settings()
    now_utc = datetime.now(timezone.utc)

    try:
        result = await db.execute(
            select(User)
            .options(selectinload(User.role_obj))
            .where(User.email == email)
        )
        user: Optional[User] = result.scalar_one_or_none()

        if user is None:
            # Timing attack mitigation: run dummy verification to equalize execution time
            verify_password(password, DUMMY_BCRYPT_HASH)
            return None

        # Check account lockout
        if user.locked_until and user.locked_until > now_utc:
            # Equalize timing then return None (or route can raise 429)
            verify_password(password, user.password_hash)
            return None

        if not verify_password(password, user.password_hash):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= settings.max_failed_logins:
                user.locked_until = now_utc + timedelta(minutes=settings.lockout_duration_minutes)
            await db.commit()
            return None

        if not user.is_active:
            return None

        # Successful authentication: reset failed attempts
        if user.failed_login_attempts > 0 or user.locked_until is not None:
            user.failed_login_attempts = 0
            user.locked_until = None
            await db.commit()

        return user

    except Exception:  # noqa: BLE001 — never surface internals to caller
        return None
