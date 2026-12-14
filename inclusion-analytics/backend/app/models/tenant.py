"""Tenant model — top-level organisational unit in the multi-tenant system."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Tenant(Base):
    __tablename__ = "tenants"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    settings: Mapped[dict] = mapped_column(
        JSON, nullable=False, default=dict, server_default="{}"
    )
    deletion_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="active", server_default="active", index=True
    )
    deletion_requested_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    deletion_scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships (back-populated from child models)
    users: Mapped[list["User"]] = relationship("User", back_populates="tenant", lazy="raise")
    datasets: Mapped[list["Dataset"]] = relationship("Dataset", back_populates="tenant", lazy="raise")
    employees: Mapped[list["Employee"]] = relationship("Employee", back_populates="tenant", lazy="raise")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Tenant id={self.id} domain={self.domain!r}>"

