"""
Pydantic V2 schemas for the Alert Engine.
Strict validation of thresholds, severity levels, filters, and lifecycle transitions.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


AlertSeverity = Literal["info", "watch", "action"]
AlertStatus = Literal["open", "acknowledged", "resolved"]
AlertType = Literal[
    "promotion_gap",
    "pay_gap",
    "representation_low",
    "attrition_concentration",
    "attrition_spike",
    "fairness_drift",
    "data_quality",
]


class AlertScope(BaseModel):
    department: Optional[str] = None
    dimension: Optional[str] = None
    group_key: Optional[str] = None
    job_level: Optional[str] = None

    model_config = ConfigDict(extra="allow")


class AlertEventRead(BaseModel):
    id: uuid.UUID
    alert_id: uuid.UUID
    actor_id: Optional[uuid.UUID] = None
    actor_email: Optional[str] = None
    action: str
    note: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AlertRead(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    dataset_id: uuid.UUID
    type: str
    severity: AlertSeverity
    title: str
    message: str
    metric: str
    scope: Dict[str, Any]
    value: Optional[float] = None
    threshold: float
    status: AlertStatus
    dedupe_key: str
    first_seen_at: datetime
    last_seen_at: datetime
    created_at: datetime
    drill_down_href: Optional[str] = None
    rule_explanation: Optional[str] = None
    events: Optional[List[AlertEventRead]] = None

    model_config = ConfigDict(from_attributes=True)


class AlertListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    total_pages: int
    items: List[AlertRead]
    suppressed_groups_note: Optional[str] = None


class AlertSummaryResponse(BaseModel):
    total_open: int
    by_severity: Dict[str, int]
    by_status: Dict[str, int]
    suppressed_groups_note: Optional[str] = None


class AlertActionRequest(BaseModel):
    note: Optional[str] = Field(None, max_length=1000, description="Optional administrative rationale note")


class AlertThresholdItem(BaseModel):
    id: uuid.UUID
    alert_type: str
    threshold: float
    severity: AlertSeverity
    enabled: bool
    updated_by: Optional[str] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AlertThresholdsResponse(BaseModel):
    tenant_id: uuid.UUID
    thresholds: List[AlertThresholdItem]


class AlertThresholdUpdateItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alert_type: AlertType
    threshold: float = Field(..., description="Numerical threshold limit")
    severity: Optional[AlertSeverity] = "watch"
    enabled: Optional[bool] = True

    @field_validator("threshold")
    @classmethod
    def validate_threshold(cls, v: float, info) -> float:
        alert_type = info.data.get("alert_type")
        if alert_type in ("representation_low", "attrition_concentration", "fairness_drift", "data_quality"):
            if v < 0.0 or v > 1.0:
                raise ValueError(f"Threshold for {alert_type} must be a ratio between 0.0 and 1.0")
        elif alert_type in ("promotion_gap", "pay_gap", "attrition_spike"):
            if v < 0.0 or v > 100.0:
                raise ValueError(f"Threshold for {alert_type} must be a positive percentage value between 0.0 and 100.0")
        return v


class AlertThresholdsUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    thresholds: List[AlertThresholdUpdateItem] = Field(..., min_length=1)


class AlertRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: Optional[uuid.UUID] = None


class AlertRunResponse(BaseModel):
    status: str
    tenant_id: uuid.UUID
    dataset_id: uuid.UUID
    alerts_created: int
    alerts_updated: int
    alerts_resolved: int
    duration_ms: int
    suppressed_groups_count: int
    message: str = "Alert evaluation completed successfully"


class AlertPreviewItem(BaseModel):
    type: str
    severity: str
    title: str
    message: str
    metric: str
    scope: Dict[str, Any]
    value: Optional[float] = None
    threshold: float
    drill_down_href: Optional[str] = None


class AlertPreviewResponse(BaseModel):
    dataset_id: Optional[uuid.UUID] = None
    total_would_trigger: int
    suppressed_count: int
    counts_by_type: Dict[str, int]
    preview_items: List[AlertPreviewItem]


