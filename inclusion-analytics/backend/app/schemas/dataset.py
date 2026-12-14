"""Pydantic v2 schemas for dataset ingestion and inspection."""
from __future__ import annotations

import datetime
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict


class DatasetResponse(BaseModel):
    """Representation of an uploaded dataset."""
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    tenant_id: uuid.UUID
    filename: str
    uploaded_by: uuid.UUID | None
    uploaded_at: datetime.datetime
    status: str
    row_count: int | None
    error_report: dict[str, Any] | None = None
    data_provenance: str = "tenant_internal"
    source_name: str | None = None
    retention_until: datetime.datetime | None = None
    purged_at: datetime.datetime | None = None


class DatasetSourceProfileResponse(BaseModel):
    """Detailed provenance profile, licence, capabilities, and label vocabulary for a dataset."""
    dataset_id: uuid.UUID
    data_provenance: str
    source_name: str
    source_version: str
    licence: str
    licence_url: str | None = None
    attribution_text: str
    retrieved_at: datetime.datetime
    checksum_sha256: str
    raw_row_count: int
    cleaned_row_count: int
    cleaning_metadata: dict[str, Any] = {}
    capabilities: dict[str, bool] = {}
    label_vocabulary: dict[str, str] = {}
    notes: str | None = None


class DatasetListResponse(BaseModel):
    """Paginated list of datasets for a tenant."""
    items: list[DatasetResponse]
    total: int
    page: int
    page_size: int
    pages: int

