"""add uk_gpg_benchmarks global reference table

Revision ID: 0009_uk_gpg_benchmarks
Revises: 0008_public_survey_provenance
Create Date: 2026-11-23 02:20:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "0009_uk_gpg_benchmarks"
down_revision: Union[str, None] = "0008_public_survey_provenance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "uk_gpg_benchmarks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("reporting_year", sa.Integer(), nullable=False, index=True),
        sa.Column("employer_size_band", sa.String(64), nullable=False, index=True),
        sa.Column("sector", sa.String(255), nullable=False, index=True),
        sa.Column("sic_code", sa.String(16), nullable=True),
        sa.Column("diff_mean_hourly_percent", sa.Float(), nullable=True),
        sa.Column("diff_median_hourly_percent", sa.Float(), nullable=True),
        sa.Column("diff_mean_bonus_percent", sa.Float(), nullable=True),
        sa.Column("diff_median_bonus_percent", sa.Float(), nullable=True),
        sa.Column("male_bonus_percent", sa.Float(), nullable=True),
        sa.Column("female_bonus_percent", sa.Float(), nullable=True),
        sa.Column("male_lower_quartile", sa.Float(), nullable=True),
        sa.Column("female_lower_quartile", sa.Float(), nullable=True),
        sa.Column("male_lower_middle_quartile", sa.Float(), nullable=True),
        sa.Column("female_lower_middle_quartile", sa.Float(), nullable=True),
        sa.Column("male_upper_middle_quartile", sa.Float(), nullable=True),
        sa.Column("female_upper_middle_quartile", sa.Float(), nullable=True),
        sa.Column("male_top_quartile", sa.Float(), nullable=True),
        sa.Column("female_top_quartile", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=False), nullable=False, server_default=sa.func.now()),
    )
    op.create_index(
        "ix_uk_gpg_benchmarks_query",
        "uk_gpg_benchmarks",
        ["reporting_year", "sector", "employer_size_band"],
    )
    op.create_index(
        "ix_uk_gpg_benchmarks_year_median",
        "uk_gpg_benchmarks",
        ["reporting_year", "diff_median_hourly_percent"],
    )
    op.create_index(
        "ix_uk_gpg_benchmarks_year_mean",
        "uk_gpg_benchmarks",
        ["reporting_year", "diff_mean_hourly_percent"],
    )


def downgrade() -> None:
    op.drop_index("ix_uk_gpg_benchmarks_year_mean", table_name="uk_gpg_benchmarks")
    op.drop_index("ix_uk_gpg_benchmarks_year_median", table_name="uk_gpg_benchmarks")
    op.drop_index("ix_uk_gpg_benchmarks_query", table_name="uk_gpg_benchmarks")
    op.drop_table("uk_gpg_benchmarks")

