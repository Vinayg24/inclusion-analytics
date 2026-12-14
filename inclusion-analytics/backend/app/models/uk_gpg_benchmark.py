"""
UK Government Gender Pay Gap Global Reference Benchmark Model.

This model stores public reference observations downloaded from the official UK Government
Gender Pay Gap reporting service (gender-pay-gap.service.gov.uk) under the Open Government
Licence v3.0 (OGL v3.0).

STRICT PRIVACY / DATA MINIMISATION RULES:
- No `tenant_id`: Global reference data accessible to all tenants.
- No `EmployerName`, `EmployerId`, or Company Number: Only aggregate distribution attributes
  (reporting_year, sector, size_band, mean/median hourly gaps, and quartiles) are stored.
- Read-only access for tenant queries.
"""
from __future__ import annotations

from datetime import datetime
import uuid

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class UKGPGBenchmark(Base):
    """
    Public UK Gender Pay Gap employer reference filing.
    Used exclusively for calculating aggregate reference percentiles (p10, p25, p50, p75, p90).
    """
    __tablename__ = "uk_gpg_benchmarks"

    id: Mapped[uuid.UUID] = mapped_column(
        sa.Uuid(),
        primary_key=True,
        default=uuid.uuid4,
    )
    reporting_year: Mapped[int] = mapped_column(
        sa.Integer(),
        nullable=False,
        index=True,
    )
    employer_size_band: Mapped[str] = mapped_column(
        sa.String(64),
        nullable=False,
        index=True,
    )
    sector: Mapped[str] = mapped_column(
        sa.String(255),
        nullable=False,
        index=True,
    )
    sic_code: Mapped[str | None] = mapped_column(
        sa.String(16),
        nullable=True,
    )
    diff_mean_hourly_percent: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    diff_median_hourly_percent: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    diff_mean_bonus_percent: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    diff_median_bonus_percent: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    male_bonus_percent: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    female_bonus_percent: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    male_lower_quartile: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    female_lower_quartile: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    male_lower_middle_quartile: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    female_lower_middle_quartile: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    male_upper_middle_quartile: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    female_upper_middle_quartile: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    male_top_quartile: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    female_top_quartile: Mapped[float | None] = mapped_column(
        sa.Float(),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        sa.DateTime(timezone=False),
        nullable=False,
        default=datetime.utcnow,
    )

    __table_args__ = (
        sa.Index("ix_uk_gpg_benchmarks_query", "reporting_year", "sector", "employer_size_band"),
        sa.Index("ix_uk_gpg_benchmarks_year_median", "reporting_year", "diff_median_hourly_percent"),
        sa.Index("ix_uk_gpg_benchmarks_year_mean", "reporting_year", "diff_mean_hourly_percent"),
    )

