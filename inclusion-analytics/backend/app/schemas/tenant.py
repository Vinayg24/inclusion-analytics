"""Pydantic v2 schemas for tenant onboarding and management."""
from __future__ import annotations

import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.auth import UserResponse


class TenantCreateRequest(BaseModel):
    """Payload for POST /tenants onboarding."""
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=2, max_length=255)
    domain: str = Field(..., min_length=3, max_length=255)
    admin_email: EmailStr
    admin_password: str = Field(..., min_length=12)


class TenantUpdateRequest(BaseModel):
    """Payload for PUT /tenants/me."""
    model_config = ConfigDict(extra="forbid")

    name: Optional[str] = Field(None, min_length=2, max_length=255)
    domain: Optional[str] = Field(None, min_length=3, max_length=255)
    assistant_enabled: Optional[bool] = Field(None, description="Enable or disable natural-language assistant")


class TenantResponse(BaseModel):
    """Public representation of a tenant."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    domain: str
    settings: Optional[dict] = Field(default_factory=dict)
    created_at: datetime.datetime


class OnboardResponse(BaseModel):
    """Response returned upon successful onboarding."""
    tenant: TenantResponse
    admin_user: UserResponse
