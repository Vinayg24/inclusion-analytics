"""Dataset model — tracks CSV uploads and their processing status."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="datasets", lazy="selectin")

    filename: Mapped[str] = mapped_column(String(512), nullable=False)

    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    uploaded_by_user: Mapped["User"] = relationship(
        "User", back_populates="uploaded_datasets", lazy="selectin"
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # "pending" | "processing" | "ready" | "failed"
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending", index=True)
    row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # JSON blob: list of {"row": int, "column": str, "error": str}
    error_report: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Provenance tracking: "tenant_internal" (default HR uploads) | "public_survey"
    data_provenance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="tenant_internal", index=True
    )

    # Privacy and Data Retention
    retention_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    purged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    employees: Mapped[list["Employee"]] = relationship(
        "Employee", back_populates="dataset", lazy="raise"
    )
    source: Mapped["DatasetSource | None"] = relationship(
        "DatasetSource",
        back_populates="dataset",
        uselist=False,
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Dataset id={self.id} filename={self.filename!r} status={self.status!r}>"

