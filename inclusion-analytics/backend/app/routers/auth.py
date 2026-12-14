"""
Authentication router — login, token refresh, logout, session lifecycle, and 2FA.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import secrets
from typing import Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from jose import JWTError, jwt
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.core.limiter import limiter
from app.core.login_throttler import is_throttled, record_login_failure, record_login_success
from app.core.totp import (
    generate_recovery_codes,
    generate_totp_secret,
    get_provisioning_uri,
    verify_recovery_code,
    verify_totp_code,
)
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.middleware.rbac import require_admin
from app.models.session import Session
from app.models.user import User
from app.schemas.auth import (
    InviteRequest,
    Login2FARequest,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    TokenResponse,
    TOTPDisableRequest,
    TOTPSetupResponse,
    TOTPVerifyRequest,
    UserResponse,
)
from app.services.audit_service import (
    ACTION_2FA_DISABLED,
    ACTION_2FA_ENABLED,
    ACTION_2FA_VERIFIED,
    ACTION_INVITE,
    ACTION_LOGIN,
    ACTION_LOGIN_FAILED,
    ACTION_LOGOUT,
    ACTION_LOGOUT_ALL,
    ACTION_TOKEN_REUSE,
    log_audit_event,
)
from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    validate_user,
    verify_password,
)
from app.services.tenant_service import add_user

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


def _get_client_ip(request: Request) -> Optional[str]:
    """Extract client IP safely from request headers or socket."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def _to_utc(dt: Optional[datetime]) -> Optional[datetime]:
    """Ensure datetime is offset-aware in UTC for safe comparisons."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Set secure httpOnly cookies for access and refresh tokens and CSRF token."""
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=settings.is_cookie_secure,
        samesite=settings.cookie_samesite,
        path="/",
        max_age=15 * 60,
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=settings.is_cookie_secure,
        samesite="strict",
        path="/auth",
        max_age=7 * 86400,
    )
    # Double-submit CSRF cookie (readable by JS to include in X-CSRF-Token header)
    csrf_token = secrets.token_hex(16)
    response.set_cookie(
        key="csrf_token",
        value=csrf_token,
        httponly=False,
        secure=settings.is_cookie_secure,
        samesite="lax",
        path="/",
        max_age=7 * 86400,
    )


def _clear_auth_cookies(response: Response) -> None:
    """Clear all authentication cookies."""
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/auth")
    response.delete_cookie(key="csrf_token", path="/")


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Authenticate user and issue token pair",
)
@limiter.limit("5/minute")
async def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Authenticate user by email and password.
    Returns short-lived access token and 7-day refresh token.
    Enforces account and IP level brute-force throttling.
    """
    client_ip = _get_client_ip(request)

    # 1. Check brute-force throttling
    throttled, reason = await is_throttled(client_ip, payload.email)
    if throttled:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=reason,
        )

    # 2. Validate user credentials with constant-time defense
    user = await validate_user(payload.email, payload.password, db)

    if user is None:
        await record_login_failure(client_ip, payload.email)
        await log_audit_event(
            action=ACTION_LOGIN_FAILED,
            db=db,
            ip_address=client_ip,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Clear throttle history on success
    await record_login_success(client_ip, payload.email)

    # 3. Check if 2FA is required for this user
    if user.totp_enabled:
        # Generate short-lived MFA challenge token (valid 5 minutes)
        mfa_payload = {
            "sub": str(user.id),
            "type": "mfa",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        }
        mfa_token = jwt.encode(mfa_payload, settings.secret_key, algorithm="HS256")
        return TokenResponse(
            access_token="",
            token_type="bearer",
            expires_in=0,
            refresh_token="",
            mfa_required=True,
            mfa_token=mfa_token,
        )

    # 4. Generate standard token pair and new session family
    role_name = user.role_obj.name if user.role_obj else "viewer"
    access_token = create_access_token(
        user_id=user.id,
        tenant_id=user.tenant_id,
        role_name=role_name,
    )
    raw_refresh, hashed_refresh = create_refresh_token()
    now_utc = datetime.now(timezone.utc)
    family_id = uuid.uuid4()

    session_row = Session(
        id=uuid.uuid4(),
        user_id=user.id,
        family_id=family_id,
        refresh_token_hash=hashed_refresh,
        expires_at=now_utc + timedelta(days=7),
        last_used_at=now_utc,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip,
        revoked=False,
    )
    db.add(session_row)

    await log_audit_event(
        action=ACTION_LOGIN,
        db=db,
        tenant_id=user.tenant_id,
        user_id=user.id,
        ip_address=client_ip,
    )

    _set_auth_cookies(response, access_token, raw_refresh)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=900,
        refresh_token=raw_refresh,
    )


@router.post(
    "/login/2fa",
    response_model=TokenResponse,
    summary="Complete two-factor authentication step",
)
@limiter.limit("5/minute")
async def login_2fa(
    request: Request,
    response: Response,
    payload: Login2FARequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Verify TOTP code or recovery code to complete login."""
    client_ip = _get_client_ip(request)

    try:
        token_data = jwt.decode(payload.mfa_token, settings.secret_key, algorithms=["HS256"])
        if token_data.get("type") != "mfa":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA token")
        user_id = uuid.UUID(token_data.get("sub"))
    except (JWTError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired MFA token")

    result = await db.execute(
        select(User).options(selectinload(User.role_obj)).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if not user or not user.is_active or not user.totp_enabled:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid user state")

    # Verify code
    code_valid = False
    if user.totp_secret and verify_totp_code(user.totp_secret, payload.totp_code):
        code_valid = True
    elif user.totp_recovery_hashes:
        matched, remaining = verify_recovery_code(payload.totp_code, user.totp_recovery_hashes)
        if matched:
            code_valid = True
            user.totp_recovery_hashes = remaining
            await db.commit()

    if not code_valid:
        await log_audit_event(
            action=ACTION_LOGIN_FAILED,
            db=db,
            user_id=user.id,
            tenant_id=user.tenant_id,
            ip_address=client_ip,
            details={"reason": "2fa_invalid_code"},
        )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid 2FA code")

    # Issue tokens
    role_name = user.role_obj.name if user.role_obj else "viewer"
    access_token = create_access_token(
        user_id=user.id,
        tenant_id=user.tenant_id,
        role_name=role_name,
    )
    raw_refresh, hashed_refresh = create_refresh_token()
    now_utc = datetime.now(timezone.utc)
    family_id = uuid.uuid4()

    session_row = Session(
        id=uuid.uuid4(),
        user_id=user.id,
        family_id=family_id,
        refresh_token_hash=hashed_refresh,
        expires_at=now_utc + timedelta(days=7),
        last_used_at=now_utc,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip,
        revoked=False,
    )
    db.add(session_row)

    await log_audit_event(
        action=ACTION_2FA_VERIFIED,
        db=db,
        tenant_id=user.tenant_id,
        user_id=user.id,
        ip_address=client_ip,
    )

    _set_auth_cookies(response, access_token, raw_refresh)

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=900,
        refresh_token=raw_refresh,
    )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Rotate refresh token with reuse detection",
)
@limiter.limit("10/minute")
async def refresh_tokens(
    request: Request,
    response: Response,
    payload: RefreshRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """
    Validate incoming refresh token, perform rotation, and detect token reuse.
    If an already revoked token is used, revokes the entire session family.
    """
    client_ip = _get_client_ip(request)
    raw_token = payload.refresh_token or request.cookies.get("refresh_token")
    if not raw_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token required")

    hashed_token = hashlib.sha256(raw_token.encode()).hexdigest()
    now_utc = datetime.now(timezone.utc)

    # 1. Lookup session row (including revoked sessions for reuse detection)
    result = await db.execute(
        select(Session)
        .options(selectinload(Session.user).selectinload(User.role_obj))
        .where(Session.refresh_token_hash == hashed_token)
    )
    session_row = result.scalar_one_or_none()

    # 2. Token Reuse Detection
    if session_row is not None and session_row.revoked:
        # A previously revoked token was presented — revoke the whole family
        await db.execute(
            update(Session)
            .where(Session.family_id == session_row.family_id)
            .values(revoked=True)
        )
        await log_audit_event(
            action=ACTION_TOKEN_REUSE,
            db=db,
            user_id=session_row.user_id,
            tenant_id=session_row.user.tenant_id if session_row.user else None,
            ip_address=client_ip,
            details={"family_id": str(session_row.family_id)},
        )
        await db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token reuse detected. All sessions in this family have been revoked.",
        )

    # 3. Not found or expired
    expires_at_utc = _to_utc(session_row.expires_at) if session_row else None
    if (
        session_row is None
        or (expires_at_utc and expires_at_utc <= now_utc)
        or session_row.user is None
        or not session_row.user.is_active
    ):
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    # 4. Enforce Absolute Session Lifetime (30 days from creation)
    max_lifetime = timedelta(days=settings.session_absolute_lifetime_days)
    created_at_utc = _to_utc(session_row.created_at)
    if created_at_utc and created_at_utc + max_lifetime < now_utc:
        session_row.revoked = True
        await db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has exceeded maximum lifetime. Please re-authenticate.",
        )

    # 5. Enforce Idle Timeout (24 hours from last use)
    idle_limit = timedelta(hours=settings.session_idle_timeout_hours)
    last_used_utc = _to_utc(session_row.last_used_at)
    if last_used_utc and last_used_utc + idle_limit < now_utc:
        session_row.revoked = True
        await db.commit()
        _clear_auth_cookies(response)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session timed out due to inactivity. Please re-authenticate.",
        )

    # 6. Rotate token: revoke current session, issue new one in same family
    session_row.revoked = True
    session_row.last_used_at = now_utc
    user = session_row.user

    role_name = user.role_obj.name if user.role_obj else "viewer"
    new_access = create_access_token(
        user_id=user.id,
        tenant_id=user.tenant_id,
        role_name=role_name,
    )
    new_raw_refresh, new_hashed_refresh = create_refresh_token()

    new_session = Session(
        id=uuid.uuid4(),
        user_id=user.id,
        family_id=session_row.family_id,
        refresh_token_hash=new_hashed_refresh,
        expires_at=now_utc + timedelta(days=7),
        created_at=session_row.created_at,  # Retain original family creation timestamp
        last_used_at=now_utc,
        user_agent=request.headers.get("user-agent"),
        ip_address=client_ip,
        revoked=False,
    )
    db.add(new_session)
    await db.commit()

    _set_auth_cookies(response, new_access, new_raw_refresh)

    return TokenResponse(
        access_token=new_access,
        token_type="bearer",
        expires_in=900,
        refresh_token=new_raw_refresh,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke active refresh token session",
)
async def logout(
    request: Request,
    response: Response,
    payload: Optional[RefreshRequest] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke the current refresh token session and clear auth cookies."""
    client_ip = _get_client_ip(request)
    raw_token = (payload.refresh_token if payload else None) or request.cookies.get("refresh_token")

    if raw_token:
        hashed_token = hashlib.sha256(raw_token.encode()).hexdigest()
        result = await db.execute(
            select(Session).where(
                Session.refresh_token_hash == hashed_token,
                Session.user_id == current_user.id,
            )
        )
        session_row = result.scalar_one_or_none()
        if session_row:
            session_row.revoked = True

    await log_audit_event(
        action=ACTION_LOGOUT,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        ip_address=client_ip,
    )
    await db.commit()
    _clear_auth_cookies(response)

    return MessageResponse(detail="Successfully logged out")


@router.post(
    "/logout-all",
    response_model=MessageResponse,
    summary="Log out everywhere (revoke all sessions for user)",
)
async def logout_all(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Revoke all active sessions for the current user across all devices."""
    client_ip = _get_client_ip(request)

    await db.execute(
        update(Session)
        .where(Session.user_id == current_user.id, Session.revoked.is_(False))
        .values(revoked=True)
    )

    await log_audit_event(
        action=ACTION_LOGOUT_ALL,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        ip_address=client_ip,
    )
    await db.commit()
    _clear_auth_cookies(response)

    return MessageResponse(detail="Successfully revoked all active sessions across all devices")


# ── 2FA Management Endpoints ─────────────────────────────────────────────────

@router.post(
    "/2fa/setup",
    response_model=TOTPSetupResponse,
    summary="Initialize TOTP two-factor configuration (Feature-flagged)",
)
async def setup_2fa(
    current_user: User = Depends(get_current_user),
) -> TOTPSetupResponse:
    """Generate TOTP shared secret and backup recovery codes."""
    secret = generate_totp_secret()
    plain_codes, _ = generate_recovery_codes(count=8)
    uri = get_provisioning_uri(secret, email=current_user.email)

    return TOTPSetupResponse(
        secret=secret,
        provisioning_uri=uri,
        recovery_codes=plain_codes,
    )


@router.post(
    "/2fa/verify",
    response_model=MessageResponse,
    summary="Confirm code and activate 2FA",
)
async def verify_and_enable_2fa(
    payload: TOTPVerifyRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Verify code against proposed or existing secret and enable 2FA on account."""
    client_ip = _get_client_ip(request)

    # If secret not yet saved, generate and verify
    secret = current_user.totp_secret or generate_totp_secret()
    if not verify_totp_code(secret, payload.code):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid verification code")

    _, recovery_hashes = generate_recovery_codes(count=8)
    current_user.totp_secret = secret
    current_user.totp_enabled = True
    current_user.totp_recovery_hashes = recovery_hashes

    await log_audit_event(
        action=ACTION_2FA_ENABLED,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        ip_address=client_ip,
    )
    await db.commit()

    return MessageResponse(detail="Two-factor authentication successfully enabled.")


@router.post(
    "/2fa/disable",
    response_model=MessageResponse,
    summary="Disable two-factor authentication",
)
async def disable_2fa(
    payload: TOTPDisableRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Disable 2FA after password and code/recovery verification."""
    client_ip = _get_client_ip(request)

    if not verify_password(payload.password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid password")

    code_valid = False
    if current_user.totp_secret and verify_totp_code(current_user.totp_secret, payload.code_or_recovery):
        code_valid = True
    elif current_user.totp_recovery_hashes:
        matched, _ = verify_recovery_code(payload.code_or_recovery, current_user.totp_recovery_hashes)
        if matched:
            code_valid = True

    if not code_valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid code or recovery code")

    current_user.totp_enabled = False
    current_user.totp_secret = None
    current_user.totp_recovery_hashes = None

    await log_audit_event(
        action=ACTION_2FA_DISABLED,
        db=db,
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        ip_address=client_ip,
    )
    await db.commit()

    return MessageResponse(detail="Two-factor authentication has been disabled.")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current authenticated user profile",
)
async def get_me(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Return profile details of currently authenticated user."""
    return UserResponse.model_validate(current_user)


@router.post(
    "/invite",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Invite a user to current tenant (Admin only)",
)
async def invite_user(
    payload: InviteRequest,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> UserResponse:
    """
    Create a new user belonging to the caller's tenant.
    Only users with 'admin' role are permitted.
    """
    client_ip = _get_client_ip(request)

    new_user = await add_user(
        email=payload.email,
        password=payload.password,
        role_name=payload.role,
        tenant_id=admin_user.tenant_id,
        db=db,
    )

    # Ensure role_obj is present for serialization
    result = await db.execute(
        select(User).options(selectinload(User.role_obj)).where(User.id == new_user.id)
    )
    new_user = result.scalar_one()

    await log_audit_event(
        action=ACTION_INVITE,
        db=db,
        tenant_id=admin_user.tenant_id,
        user_id=admin_user.id,
        resource=f"users/{new_user.id}",
        ip_address=client_ip,
    )

    return UserResponse.model_validate(new_user)
