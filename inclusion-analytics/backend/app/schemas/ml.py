"""
Pydantic schemas for Machine Learning endpoints: model info, global importance,
department risk summaries, paginated predictions, local SHAP explanations, and rescoring.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ModelInfoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    version: str
    state: str  # "ready" | "model_unavailable"
    trained_date: str
    framework: str
    metrics_summary: Dict[str, Any]
    thresholds: Dict[str, Any]
    intended_use_disclaimer: str
    features_used: List[str]


class ImportanceItem(BaseModel):
    feature: str
    label: str
    importance: float
    direction_hint: str


class GlobalImportanceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model_name: str
    model_version: str
    items: List[ImportanceItem]
    disclaimer: str


class DepartmentRiskCounts(BaseModel):
    department: str
    total_headcount: Optional[int] = None
    low_risk_count: Optional[int] = None
    medium_risk_count: Optional[int] = None
    high_risk_count: Optional[int] = None
    high_risk_percentage: Optional[float] = None
    suppressed: bool = False
    complementary_suppressed: bool = False


class RiskSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tenant_id: str
    dataset_id: str
    model_version: str
    total_evaluated: int
    suppressed_departments_count: int
    departments: List[DepartmentRiskCounts]


class PredictionItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_ref: str
    department: Optional[str] = None
    job_level: Optional[str] = None
    risk_band: Optional[str] = None  # null if suppressed
    suppressed: bool = False
    created_at: datetime


class PredictionListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dataset_id: str
    model_version: str
    total: int
    page: int
    page_size: int
    items: List[PredictionItem]


class FactorItem(BaseModel):
    feature: str
    label: str
    shap_value: float
    direction: str
    plain_text: str


class WaterfallItem(BaseModel):
    label: str
    start: float
    end: float
    delta: float
    direction: str


class LocalExplanationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_ref: str
    score: float
    risk_band: str
    model_name: str
    model_version: str
    base_value: float
    top_factors: List[FactorItem]
    waterfall: List[WaterfallItem]
    plain_language_sentences: List[str]
    disclaimer: str


class RescoreRequest(BaseModel):
    dataset_id: uuid.UUID
    model_version: str = "1.0.0"


class RescoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    status: str
    tenant_id: str
    dataset_id: str
    model_version: str
    predictions_count: int
    explanations_count: int
    duration_ms: float
    message: str

