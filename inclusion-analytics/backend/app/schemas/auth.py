"""Pydantic v2 schemas for authentication, tokens, and user representations."""
from __future__ import annotations

import datetime
from typing import Any, Optional
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class LoginRequest(BaseModel):
    """Payload for POST /auth/login."""
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """Token response returned upon successful login or token refresh."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900  # seconds (15 minutes)
    refresh_token: str
    mfa_required: bool = False
    mfa_token: Optional[str] = None


class RefreshRequest(BaseModel):
    """Payload for POST /auth/refresh and POST /auth/logout."""
    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(..., min_length=1)


class InviteRequest(BaseModel):
    """Payload for POST /auth/invite (admin only)."""
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    role: str = Field(default="viewer", pattern="^(admin|viewer)$")
    password: str = Field(..., min_length=12)


class TOTPSetupResponse(BaseModel):
    """Response containing provisioned TOTP secret and recovery codes."""
    secret: str
    provisioning_uri: str
    recovery_codes: list[str]


class TOTPVerifyRequest(BaseModel):
    """Payload for enabling TOTP with verification code."""
    model_config = ConfigDict(extra="forbid")

    code: str = Field(..., min_length=6, max_length=6, pattern="^[0-9]{6}$")


class TOTPDisableRequest(BaseModel):
    """Payload for disabling TOTP with password and code or recovery code."""
    model_config = ConfigDict(extra="forbid")

    password: str = Field(..., min_length=1)
    code_or_recovery: str = Field(..., min_length=6)


class Login2FARequest(BaseModel):
    """Payload for completing second step of 2FA login."""
    model_config = ConfigDict(extra="forbid")

    mfa_token: str = Field(..., min_length=1)
    totp_code: str = Field(..., min_length=6)


class UserResponse(BaseModel):
    """Public representation of a user."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    role: str
    tenant_id: uuid.UUID
    is_active: bool
    created_at: datetime.datetime

    @model_validator(mode="before")
    @classmethod
    def populate_role_from_orm(cls, data: Any) -> Any:
        if hasattr(data, "role_obj") and getattr(data, "role_obj") is not None:
            return {
                "id": data.id,
                "email": data.email,
                "role": data.role_obj.name,
                "tenant_id": data.tenant_id,
                "is_active": data.is_active,
                "created_at": data.created_at,
            }
        return data


class MessageResponse(BaseModel):
    """Generic message response."""
    detail: str
