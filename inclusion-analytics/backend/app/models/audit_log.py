"""AuditLog model — immutable record of every significant action in the system."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional
import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, JSON, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.tenant import Tenant
    from app.models.user import User


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4
    )
    # nullable — system events may not have a tenant
    tenant_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("tenants.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # nullable — automated jobs may not have a user
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    # e.g. "USER_LOGIN", "DATASET_UPLOAD", "REPORT_VIEWED"
    action: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    # e.g. "datasets/uuid" or "employees"
    resource: Mapped[str | None] = mapped_column(String(512), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)  # IPv6 max len

    # Hardening fields (Audit Requirement 1)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    outcome: Mapped[str] = mapped_column(
        String(16), nullable=False, default="success", server_default="success", index=True
    )
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Relationships
    user: Mapped[Optional["User"]] = relationship("User", lazy="selectin")
    tenant: Mapped[Optional["Tenant"]] = relationship("Tenant", lazy="selectin")

    __table_args__ = (
        # Composite index for per-tenant chronological queries
        Index("ix_audit_log_tenant_timestamp", "tenant_id", "timestamp"),
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<AuditLog action={self.action!r} tenant={self.tenant_id}>"

