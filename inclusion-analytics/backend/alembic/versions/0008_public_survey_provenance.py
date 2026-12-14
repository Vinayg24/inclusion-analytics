"""public survey provenance and external dataset sources

Revision ID: 0008_public_survey_provenance
Revises: 0007_privacy_and_data_controls
Create Date: 2026-11-23 01:30:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "0008_public_survey_provenance"
down_revision: Union[str, None] = "0007_privacy_and_data_controls"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"

    # 1. Add data_provenance to datasets table
    with op.batch_alter_table("datasets") as batch_op:
        batch_op.add_column(
            sa.Column(
                "data_provenance",
                sa.String(32),
                nullable=False,
                server_default="tenant_internal",
            )
        )
        batch_op.create_index("ix_datasets_data_provenance", ["data_provenance"])

    # 2. Create dataset_sources table
    op.create_table(
        "dataset_sources",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "dataset_id",
            sa.Uuid(),
            sa.ForeignKey("datasets.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
            index=True,
        ),
        sa.Column(
            "tenant_id",
            sa.Uuid(),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("source_name", sa.String(255), nullable=False),
        sa.Column("source_version", sa.String(50), nullable=False),
        sa.Column("licence", sa.String(255), nullable=False),
        sa.Column("attribution_text", sa.Text(), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("checksum_sha256", sa.String(64), nullable=False),
        sa.Column("raw_row_count", sa.Integer(), nullable=False),
        sa.Column("cleaned_row_count", sa.Integer(), nullable=False),
        sa.Column("cleaning_metadata", sa.JSON(), nullable=False),
        sa.Column("capabilities", sa.JSON(), nullable=False),
        sa.Column("label_vocabulary", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("dataset_sources")
    with op.batch_alter_table("datasets") as batch_op:
        batch_op.drop_index("ix_datasets_data_provenance")
        batch_op.drop_column("data_provenance")

