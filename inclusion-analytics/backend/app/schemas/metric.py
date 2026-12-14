"""Pydantic schemas for metrics pipeline, queries, and charting endpoints."""
from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional
import uuid
from pydantic import BaseModel, ConfigDict, Field


# ── Recomputation Schemas ───────────────────────────────────────────────────

class RecomputeMetricsRequest(BaseModel):
    """Payload to trigger manual metrics recomputation."""
    dataset_id: uuid.UUID = Field(..., description="ID of the dataset to recompute metrics for")
    include_intersectional: bool = Field(
        default=True, description="Whether to include gender x ethnicity compound metrics"
    )

    model_config = ConfigDict(from_attributes=True)


class MetricCountSummary(BaseModel):
    representation: int
    promotion_gap: int
    pay_gap: int
    attrition: int
    total: int
    elapsed_seconds: float


class RecomputeMetricsResponse(BaseModel):
    status: str = "completed"
    tenant_id: uuid.UUID
    dataset_id: uuid.UUID
    results: MetricCountSummary


# ── Trend Schemas ───────────────────────────────────────────────────────────

class TrendPoint(BaseModel):
    dataset_id: uuid.UUID
    period_label: str
    computed_at: datetime
    value: Optional[float] = None
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    significance: Optional[str] = None
    suppressed: bool = False

    model_config = ConfigDict(from_attributes=True)


class TrendResponse(BaseModel):
    metric: str
    dimension: Optional[str] = None
    department: Optional[str] = None
    points: list[TrendPoint]


# ── Heatmap Schemas ─────────────────────────────────────────────────────────

class HeatmapCell(BaseModel):
    row: str
    column: str
    value: Optional[float] = None
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    significance: Optional[str] = None
    adjusted_significance: Optional[str] = None
    suppressed: bool = False

    model_config = ConfigDict(from_attributes=True)


class HeatmapResponse(BaseModel):
    metric: str
    dimension: str
    rows: list[str]
    columns: list[str]
    cells: list[HeatmapCell]


# ── Composition Schemas ─────────────────────────────────────────────────────

class CompositionGroupItem(BaseModel):
    group: str
    institution_count: Optional[int] = None
    institution_share: Optional[float] = None
    department_count: Optional[int] = None
    department_share: Optional[float] = None
    suppressed: bool = False
    complementary_suppressed: bool = False

    model_config = ConfigDict(from_attributes=True)


class CompositionResponse(BaseModel):
    dimension: str
    department: Optional[str] = None
    total_institution_headcount: int
    total_department_headcount: Optional[int] = None
    groups: list[CompositionGroupItem]


# ── Insights Schemas ────────────────────────────────────────────────────────

class InsightItem(BaseModel):
    text: str
    severity: Literal["info", "watch", "action"]
    link: str
    metric: str

    model_config = ConfigDict(from_attributes=True)


class InsightsResponse(BaseModel):
    insights: list[InsightItem]


# ── Institutional Summary Schemas ───────────────────────────────────────────

class MetricKpiSchema(BaseModel):
    id: Literal["representation", "promotion_gap", "pay_gap", "attrition"]
    title: str
    tooltipDefinition: str
    value: str
    rawValue: Optional[float] = None
    unit: Optional[str] = None
    deltaLabel: str
    deltaDirection: Literal["positive", "negative", "neutral"]
    status: Literal["on_track", "watch", "action_needed", "suppressed"]
    statusLabel: str
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    significance: Optional[str] = None
    adjusted_significance: Optional[str] = None
    sparkline: list[float] = Field(default_factory=list)
    isSuppressed: bool = False

    model_config = ConfigDict(from_attributes=True)


class TopInsightSummary(BaseModel):
    headline: str
    supporting_text: str
    drill_down_href: str
    severity: Literal["on_track", "watch", "action_needed", "suppressed"]

    model_config = ConfigDict(from_attributes=True)


class MetricsDictSummary(BaseModel):
    representation: MetricKpiSchema
    promotion_gap: MetricKpiSchema
    pay_gap: MetricKpiSchema
    attrition: MetricKpiSchema

    model_config = ConfigDict(from_attributes=True)


class MetricsSummaryResponse(BaseModel):
    tenant_name: str
    as_of_date: str
    total_headcount: int
    suppressed_count: int
    unresolved_gaps_count: int
    top_insight: TopInsightSummary
    metrics: MetricsDictSummary

    model_config = ConfigDict(from_attributes=True)


# ── Pay Gap Decomposition Schemas ──────────────────────────────────────────

class DecompositionFactorItem(BaseModel):
    factor_group: str
    variables: list[str] = Field(default_factory=list)
    log_diff: float
    percent_of_gap: float
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None


class DecompositionExplainedSummary(BaseModel):
    log_diff: float
    percent_of_gap: float
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    factors: list[DecompositionFactorItem] = Field(default_factory=list)


class DecompositionUnexplainedSummary(BaseModel):
    log_diff: float
    percent_of_gap: float
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None


class PayGapDecompositionResponse(BaseModel):
    status: str
    dataset_id: Optional[uuid.UUID] = None
    dimension: Optional[str] = None
    focal_group: Optional[str] = None
    reference_group: Optional[str] = None
    sample_sizes: dict[str, int] = Field(default_factory=dict)
    decomposition_variant: Optional[str] = None
    currency: Optional[str] = "USD"
    total_gap_log: Optional[float] = None
    total_gap_percent: Optional[float] = None
    ci_low: Optional[float] = None
    ci_high: Optional[float] = None
    explained: Optional[DecompositionExplainedSummary] = None
    unexplained: Optional[DecompositionUnexplainedSummary] = None
    summary_sentence: Optional[str] = None
    limitation_disclaimer: str = (
        "Unexplained does not mean discrimination. It can reflect factors not measured here."
    )
    covariates_used: list[str] = Field(default_factory=list)
    protected_attributes_excluded: list[str] = Field(default_factory=list)
    model_diagnostics: Optional[dict] = None
    message: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


