"""
ORM models for the Alert Engine: alerts, alert_thresholds, and alert_events.
Supports multi-tenant isolation, deduplication, escalation, and full lifecycle tracking.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Alert(Base):
    """
    Active, acknowledged, or resolved institutional alert triggered by equity, retention,
    fairness, or data quality rules.
    """
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    type: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )  # promotion_gap, pay_gap, representation_low, attrition_concentration, attrition_spike, fairness_drift, data_quality
    severity: Mapped[str] = mapped_column(
        String(16), nullable=False, index=True  # "info" | "watch" | "action"
    )
    title: Mapped[str] = mapped_column(
        String(255), nullable=False
    )
    message: Mapped[str] = mapped_column(
        Text, nullable=False
    )
    metric: Mapped[str] = mapped_column(
        String(64), nullable=False
    )
    scope: Mapped[Dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )  # e.g. {"department": "Engineering", "dimension": "gender", "group_key": "Female"}
    value: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    threshold: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="open", index=True  # "open" | "acknowledged" | "resolved"
    )
    dedupe_key: Mapped[str] = mapped_column(
        String(255), nullable=False, index=True
    )
    first_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationship to historical audit events
    events: Mapped[List["AlertEvent"]] = relationship(
        "AlertEvent",
        back_populates="alert",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_alerts_tenant_status", "tenant_id", "status"),
        Index("ix_alerts_tenant_dedupe", "tenant_id", "dedupe_key"),
        Index("ix_alerts_tenant_dataset", "tenant_id", "dataset_id"),
        Index("ix_alerts_tenant_created", "tenant_id", "created_at"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Alert {self.id} type={self.type!r} severity={self.severity!r} status={self.status!r}>"


class AlertThreshold(Base):
    """
    Configurable threshold per tenant and alert type with custom severity and toggle.
    """
    __tablename__ = "alert_thresholds"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    alert_type: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    threshold: Mapped[float] = mapped_column(
        Float, nullable=False
    )
    severity: Mapped[str] = mapped_column(
        String(16), nullable=False, default="watch"  # "info" | "watch" | "action"
    )
    enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    updated_by: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("tenant_id", "alert_type", name="uq_tenant_alert_type"),
        Index("ix_alert_thresholds_tenant", "tenant_id"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AlertThreshold tenant={self.tenant_id} type={self.alert_type!r} threshold={self.threshold}>"


class AlertEvent(Base):
    """
    Historical lifecycle event for an alert: creation, acknowledgment, resolution, escalation.
    """
    __tablename__ = "alert_events"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    alert_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    actor_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    action: Mapped[str] = mapped_column(
        String(32), nullable=False  # "created" | "acknowledged" | "resolved" | "escalated"
    )
    note: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    alert: Mapped["Alert"] = relationship("Alert", back_populates="events")

    __table_args__ = (
        Index("ix_alert_events_alert_created", "alert_id", "created_at"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AlertEvent alert={self.alert_id} action={self.action!r} at={self.created_at}>"
