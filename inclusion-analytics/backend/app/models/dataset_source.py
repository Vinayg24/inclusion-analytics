"""DatasetSource model — tracks provenance, licence, attribution, and capabilities for external datasets."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DatasetSource(Base):
    __tablename__ = "dataset_sources"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, default=uuid.uuid4, index=True
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    dataset: Mapped["Dataset"] = relationship(
        "Dataset", back_populates="source", lazy="selectin"
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    tenant: Mapped["Tenant"] = relationship(
        "Tenant", lazy="raise"
    )

    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_version: Mapped[str] = mapped_column(String(50), nullable=False)
    licence: Mapped[str] = mapped_column(String(255), nullable=False)
    attribution_text: Mapped[str] = mapped_column(Text, nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)

    raw_row_count: Mapped[int] = mapped_column(Integer, nullable=False)
    cleaned_row_count: Mapped[int] = mapped_column(Integer, nullable=False)

    # Detailed cleaning filters, exclusions, winsorization bounds
    cleaning_metadata: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Feature gating flags: can_calculate_pay_gap, can_calculate_representation, can_calculate_promotion, can_calculate_attrition, can_run_ml
    capabilities: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Label overrides: e.g. {"department": "Role", "tenure": "Experience"}
    label_vocabulary: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<DatasetSource source_name={self.source_name!r} version={self.source_version!r} dataset_id={self.dataset_id}>"

