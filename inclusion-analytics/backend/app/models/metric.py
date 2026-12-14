"""
Metrics models — persisted core inclusion metrics per tenant and dataset.

Tables:
- metrics_representation: Representation ratio, raw group share, institutional share, headcount.
- metrics_promotion_gap: Promotion rate disparity relative to reference group in percentage points.
- metrics_pay_gap: Median compensation disparity (unadjusted and within-job-level).
- metrics_attrition: Departure rate per demographic cohort.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.dataset import Dataset

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MetricRepresentation(Base):
    """
    Representation ratio:
    (group's share of unit) / (group's share of institution).
    """
    __tablename__ = "metrics_representation"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tenant: Mapped["Tenant"] = relationship("Tenant", lazy="raise")

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset: Mapped["Dataset"] = relationship("Dataset", lazy="raise")

    department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_level: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # "gender" | "ethnicity" | "intersectional"
    dimension: Mapped[str] = mapped_column(String(32), nullable=False)
    group_key: Mapped[str] = mapped_column(String(128), nullable=False)
    group_size: Mapped[int] = mapped_column(Integer, nullable=False)

    # Representation ratio (e.g. 1.0 = parity, < 1.0 = under-represented)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Institutional share (benchmark proportion, e.g. 0.20 for 20%)
    reference_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Raw breakdown metadata: {"group_share": float, "inst_share": float, "unit_size": int, ...}
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Uncertainty & statistical confidence intervals (95% Bootstrap Percentile)
    ci_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    ci_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    n_boot: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    p_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    significance: Mapped[str | None] = mapped_column(String(32), nullable=True)
    adjusted_significance: Mapped[str | None] = mapped_column(String(32), nullable=True)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        Index("ix_metrics_rep_lookup", "tenant_id", "dataset_id", "department"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MetricRepresentation {self.group_key} dept={self.department} val={self.value}>"


class MetricPromotionGap(Base):
    """
    Promotion gap:
    Promotion rate of group minus promotion rate of reference group, in percentage points.
    """
    __tablename__ = "metrics_promotion_gap"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tenant: Mapped["Tenant"] = relationship("Tenant", lazy="raise")

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset: Mapped["Dataset"] = relationship("Dataset", lazy="raise")

    department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_level: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # "gender" | "ethnicity" | "intersectional"
    dimension: Mapped[str] = mapped_column(String(32), nullable=False)
    group_key: Mapped[str] = mapped_column(String(128), nullable=False)
    group_size: Mapped[int] = mapped_column(Integer, nullable=False)

    # Promotion gap in percentage points (e.g. -12.5 means 12.5 percentage points lower)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Reference group promotion rate (e.g. 0.30 for 30%)
    reference_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Additional context: {"group_promotions": int, "group_rate": float, ...}
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Uncertainty & statistical confidence intervals (95% Bootstrap Percentile)
    ci_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    ci_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    n_boot: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    p_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    significance: Mapped[str | None] = mapped_column(String(32), nullable=True)
    adjusted_significance: Mapped[str | None] = mapped_column(String(32), nullable=True)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        Index("ix_metrics_promo_lookup", "tenant_id", "dataset_id", "department"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MetricPromotionGap {self.group_key} dept={self.department} gap={self.value}>"


class MetricPayGap(Base):
    """
    Pay gap:
    (median ref - median group) / median ref * 100%.
    Computed unadjusted (dept-wide, job_level=None) and within-job-level.
    """
    __tablename__ = "metrics_pay_gap"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tenant: Mapped["Tenant"] = relationship("Tenant", lazy="raise")

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset: Mapped["Dataset"] = relationship("Dataset", lazy="raise")

    department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_level: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # "gender" | "ethnicity" | "intersectional"
    dimension: Mapped[str] = mapped_column(String(32), nullable=False)
    group_key: Mapped[str] = mapped_column(String(128), nullable=False)
    group_size: Mapped[int] = mapped_column(Integer, nullable=False)

    # Pay gap percentage (e.g. 10.5 means group median is 10.5% lower than reference median)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Reference group median salary
    reference_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Additional context: {"group_median": float, "ref_median": float, "status": "ok"}
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Uncertainty & statistical confidence intervals (95% Bootstrap Percentile)
    ci_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    ci_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    n_boot: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    p_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    significance: Mapped[str | None] = mapped_column(String(32), nullable=True)
    adjusted_significance: Mapped[str | None] = mapped_column(String(32), nullable=True)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        Index("ix_metrics_pay_lookup", "tenant_id", "dataset_id", "department"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return (
            f"<MetricPayGap {self.group_key} dept={self.department} "
            f"level={self.job_level} gap={self.value}>"
        )


class MetricAttrition(Base):
    """
    Attrition rate by group:
    leavers / headcount per group.
    """
    __tablename__ = "metrics_attrition"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tenant: Mapped["Tenant"] = relationship("Tenant", lazy="raise")

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset: Mapped["Dataset"] = relationship("Dataset", lazy="raise")

    department: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_level: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # "gender" | "ethnicity" | "intersectional"
    dimension: Mapped[str] = mapped_column(String(32), nullable=False)
    group_key: Mapped[str] = mapped_column(String(128), nullable=False)
    group_size: Mapped[int] = mapped_column(Integer, nullable=False)

    # Attrition rate percentage (e.g. 15.0 means 15% leavers)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    # Reference group attrition rate
    reference_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Additional context: {"leavers": int, "group_size": int, "ref_leavers": int, "ref_size": int}
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Uncertainty & statistical confidence intervals (95% Bootstrap Percentile)
    ci_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    ci_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    n_boot: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    p_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    significance: Mapped[str | None] = mapped_column(String(32), nullable=True)
    adjusted_significance: Mapped[str | None] = mapped_column(String(32), nullable=True)

    computed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        Index("ix_metrics_att_lookup", "tenant_id", "dataset_id", "department"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<MetricAttrition {self.group_key} dept={self.department} rate={self.value}>"
