"""Pydantic v2 schemas for Privacy, Consent, and Data Controls."""
from __future__ import annotations

import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ConsentStatusResponse(BaseModel):
    """Status of pre-upload compliance consent for caller."""
    has_consented: bool
    active_version: str
    accepted_version: Optional[str] = None
    accepted_at: Optional[datetime.datetime] = None
    text_hash: Optional[str] = None


class ConsentAcceptRequest(BaseModel):
    """Payload for POST /privacy/consent."""
    model_config = ConfigDict(extra="forbid")

    version: str = Field(..., min_length=1, max_length=32)
    authority_confirmed: bool
    deidentification_confirmed: bool

    @model_validator(mode="after")
    def validate_both_confirmed(self) -> "ConsentAcceptRequest":
        if not self.authority_confirmed:
            raise ValueError("You must confirm authority and lawful basis to upload institutional data.")
        if not self.deidentification_confirmed:
            raise ValueError("You must confirm that data has been appropriately pseudonymised or anonymised.")
        return self


class ConsentHistoryItem(BaseModel):
    """Audit entry of an accepted consent notice."""
    id: uuid.UUID
    user_email: Optional[str] = None
    version: str
    text_hash: str
    accepted_at: datetime.datetime
    ip_address: Optional[str] = None


class ConsentHistoryResponse(BaseModel):
    """List of all historical consents for current tenant."""
    items: list[ConsentHistoryItem]


class PrivacySettingsResponse(BaseModel):
    """Institutional privacy and retention configuration."""
    tenant_id: uuid.UUID
    suppression_threshold: int = 5
    individual_explanations_enabled: bool = True
    data_retention_months: int = 12
    keep_aggregates_after_purge: bool = False
    data_provenance: str = "demo"
    deletion_status: str = "active"
    deletion_requested_at: Optional[datetime.datetime] = None
    deletion_scheduled_at: Optional[datetime.datetime] = None


class PrivacySettingsUpdateRequest(BaseModel):
    """Payload for updating privacy and data retention settings."""
    model_config = ConfigDict(extra="forbid")

    individual_explanations_enabled: Optional[bool] = None
    data_retention_months: Optional[int] = Field(None, ge=1, le=60)
    keep_aggregates_after_purge: Optional[bool] = None


class InstitutionDeletionRequest(BaseModel):
    """Payload for requesting institutional account deletion."""
    model_config = ConfigDict(extra="forbid")

    confirm_institution_name: str = Field(..., min_length=1, max_length=255)


class InstitutionDeletionResponse(BaseModel):
    """Response returned when 7-day cooling-off deletion is scheduled."""
    status: str
    deletion_requested_at: datetime.datetime
    deletion_scheduled_at: datetime.datetime
    cooling_off_days_remaining: int
    message: str


class RetentionPurgeResponse(BaseModel):
    """Result of an automated or manual retention purge job."""
    dry_run: bool
    retention_months: int
    cutoff_date: datetime.datetime
    datasets_purged: int
    employees_purged: int
    predictions_purged: int
    aggregates_retained: bool

