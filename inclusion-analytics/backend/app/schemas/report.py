"""Pydantic schemas for on-demand and scheduled Inclusion Reports."""
from __future__ import annotations

from datetime import datetime
from typing import List, Literal, Optional
import uuid

from pydantic import BaseModel, Field, field_validator


ALL_REPORT_SECTIONS: List[str] = [
    "executive_summary",
    "kpis",
    "charts",
    "decomposition",
    "benchmarks",
    "alerts",
    "data_protection",
    "methodology",
    "limitations",
]

VALID_REPORT_SECTIONS = set(ALL_REPORT_SECTIONS)
VALID_REPORT_FORMATS = {"pdf", "docx"}


class ReportGenerateRequest(BaseModel):
    dataset_id: Optional[uuid.UUID] = Field(
        None,
        description="Target completed dataset snapshot UUID. Defaults to latest completed dataset.",
    )
    period_label: str = Field(
        default="Current Reporting Cycle",
        min_length=2,
        max_length=128,
        description="Human-readable reporting period label shown on report cover.",
    )
    sections: List[str] = Field(
        default_factory=lambda: list(ALL_REPORT_SECTIONS),
        description="Ordered list of report sections to include.",
    )
    formats: List[Literal["pdf", "docx"]] = Field(
        default_factory=lambda: ["pdf", "docx"],
        description="Document output formats to generate.",
    )
    confirm_aggregate_only: bool = Field(
        default=True,
        description="Explicit administrator acknowledgement that reports contain aggregate data only.",
    )

    @field_validator("sections")
    @classmethod
    def validate_sections(cls, v: List[str]) -> List[str]:
        cleaned: List[str] = []
        for s in v:
            norm = s.strip().lower()
            if norm not in VALID_REPORT_SECTIONS:
                raise ValueError(f"Unsupported report section '{s}'. Allowed: {sorted(VALID_REPORT_SECTIONS)}")
            if norm not in cleaned:
                cleaned.append(norm)
        if not cleaned:
            raise ValueError("At least one report section must be selected.")
        return cleaned

    @field_validator("formats")
    @classmethod
    def validate_formats(cls, v: List[str]) -> List[str]:
        cleaned: List[str] = []
        for fmt in v:
            norm = fmt.strip().lower()
            if norm not in VALID_REPORT_FORMATS:
                raise ValueError(f"Unsupported format '{fmt}'. Allowed: pdf, docx")
            if norm not in cleaned:
                cleaned.append(norm)
        if not cleaned:
            raise ValueError("At least one report format ('pdf' or 'docx') must be selected.")
        return cleaned


class ReportDownloadLinks(BaseModel):
    pdf: Optional[str] = None
    docx: Optional[str] = None
    expires_at: datetime


class ReportResponse(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    dataset_id: Optional[uuid.UUID] = None
    title: str
    period_label: str
    status: Literal["queued", "running", "succeeded", "failed"]
    trigger_type: Literal["on_demand", "scheduled_monthly"]
    data_provenance: Optional[str] = None
    sections: List[str]
    formats: List[str]
    suppressed_groups_count: Optional[int] = None
    error_message: Optional[str] = None
    download_links: Optional[ReportDownloadLinks] = None
    expires_at: Optional[datetime] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ReportListResponse(BaseModel):
    items: List[ReportResponse]
    total: int
    retention_months: int


class ReportScheduleConfig(BaseModel):
    enabled: bool = Field(default=False, description="Enable automatic monthly generation.")
    day_of_month: int = Field(
        default=1,
        ge=1,
        le=28,
        description="Day of month (1-28) to trigger monthly report generation.",
    )
    hour_utc: int = Field(
        default=6,
        ge=0,
        le=23,
        description="UTC hour (0-23) when the monthly check runs.",
    )
    sections: List[str] = Field(
        default_factory=lambda: list(ALL_REPORT_SECTIONS),
        description="Report sections included in scheduled runs.",
    )
    formats: List[Literal["pdf", "docx"]] = Field(
        default_factory=lambda: ["pdf", "docx"],
        description="Output formats for scheduled runs.",
    )

    @field_validator("sections")
    @classmethod
    def validate_schedule_sections(cls, v: List[str]) -> List[str]:
        return ReportGenerateRequest.validate_sections(v)

    @field_validator("formats")
    @classmethod
    def validate_schedule_formats(cls, v: List[str]) -> List[str]:
        return ReportGenerateRequest.validate_formats(v)
