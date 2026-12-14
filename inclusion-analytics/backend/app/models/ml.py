"""
Database models for Machine Learning predictions, explainability, registry, and global feature importance.
Enforces multi-tenant isolation with composite indexes and cascade deletions.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, JSON, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Prediction(Base):
    """
    Individual turnover risk prediction scored for an employee record in a dataset snapshot.
    Stores discrete risk band alongside numerical confidence score.
    """
    __tablename__ = "predictions"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    employee_ref: Mapped[str] = mapped_column(
        String(128), nullable=False, index=True
    )
    model_name: Mapped[str] = mapped_column(
        String(128), nullable=False, default="attrition_platform"
    )
    model_version: Mapped[str] = mapped_column(
        String(64), nullable=False, default="1.0.0"
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_band: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True  # "Low", "Medium", "High"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # One-to-one relationship to Explanation
    explanation: Mapped[Optional["Explanation"]] = relationship(
        "Explanation",
        back_populates="prediction",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_predictions_tenant_dataset_risk", "tenant_id", "dataset_id", "risk_band"),
        Index("ix_predictions_tenant_employee", "tenant_id", "employee_ref"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Prediction id={self.id} ref={self.employee_ref!r} band={self.risk_band!r}>"


class Explanation(Base):
    """
    Local SHAP feature attribution and waterfall breakdown for a prediction.
    Stores additive feature attributions and visual waterfall chart steps.
    """
    __tablename__ = "explanations"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    prediction_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("predictions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    base_value: Mapped[float] = mapped_column(Float, nullable=False)
    top_factors: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    waterfall: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    prediction: Mapped["Prediction"] = relationship(
        "Prediction", back_populates="explanation"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Explanation id={self.id} pred_id={self.prediction_id}>"


class ModelRegistry(Base):
    """
    Catalog of trained model artifacts, cross-validation metrics, and operating decision thresholds.
    """
    __tablename__ = "model_registry"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    version: Mapped[str] = mapped_column(
        String(64), nullable=False, unique=True, index=True
    )
    metrics: Mapped[Dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    threshold: Mapped[Dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ModelRegistry name={self.name!r} v={self.version!r}>"


class GlobalImportance(Base):
    """
    Aggregate global SHAP feature importance for a given model version.
    Reveals no individual employee information.
    """
    __tablename__ = "global_importance"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    model_version: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    items: Mapped[List[Dict[str, Any]]] = mapped_column(
        JSON, nullable=False, default=list
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<GlobalImportance v={self.model_version!r} items={len(self.items)}>"
