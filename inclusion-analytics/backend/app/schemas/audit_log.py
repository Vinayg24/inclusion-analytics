"""
Pydantic schemas for the Audit Log API.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class AuditLogItemSchema(BaseModel):
    id: uuid.UUID
    tenant_id: Optional[uuid.UUID] = None
    user_id: Optional[uuid.UUID] = None
    user_email: Optional[str] = None
    action: str
    resource: Optional[str] = None
    timestamp: datetime
    ip_address: Optional[str] = None
    ip_masked: bool = True
    request_id: Optional[str] = None
    user_agent: Optional[str] = None
    outcome: Literal["success", "denied", "error"] = "success"
    details: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)


class AuditLogListResponse(BaseModel):
    items: List[AuditLogItemSchema]
    total: int
    page: int
    page_size: int
    total_pages: int

    model_config = ConfigDict(from_attributes=True)


class RevealIPResponse(BaseModel):
    id: uuid.UUID
    ip_address: Optional[str] = None
    revealed_by: uuid.UUID
    revealed_at: datetime

    model_config = ConfigDict(from_attributes=True)

