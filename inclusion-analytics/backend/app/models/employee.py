"""Employee model — individual HR record within a tenant dataset."""
from __future__ import annotations

import uuid
from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="employees", lazy="raise")

    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    dataset: Mapped["Dataset"] = relationship("Dataset", back_populates="employees", lazy="raise")

    # Original identifier from source system (not globally unique)
    employee_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)

    department: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    gender: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ethnicity: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # Years at the company (float allows partial-year precision)
    tenure: Mapped[float | None] = mapped_column(Float, nullable=True)
    job_level: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    salary: Mapped[float | None] = mapped_column(Float, nullable=True)

    promoted_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    attrited_flag: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    hire_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Employee employee_id={self.employee_id!r} tenant={self.tenant_id}>"

