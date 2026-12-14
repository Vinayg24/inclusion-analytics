"""metrics tables: metrics_representation, metrics_promotion_gap, metrics_pay_gap, metrics_attrition

Revision ID: 0002_metrics_tables
Revises: 0001_initial_schema
Create Date: 2026-11-13 04:30:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "0002_metrics_tables"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── metrics_representation ─────────────────────────────────────────────
    op.create_table(
        "metrics_representation",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("datasets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department", sa.String(255), nullable=True),
        sa.Column("job_level", sa.String(64), nullable=True),
        sa.Column("dimension", sa.String(32), nullable=False),
        sa.Column("group_key", sa.String(128), nullable=False),
        sa.Column("group_size", sa.Integer(), nullable=False),
        sa.Column("value", sa.Float(), nullable=True),
        sa.Column("reference_value", sa.Float(), nullable=True),
        sa.Column("details", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_metrics_representation_id", "metrics_representation", ["id"])
    op.create_index("ix_metrics_representation_tenant_id", "metrics_representation", ["tenant_id"])
    op.create_index("ix_metrics_representation_dataset_id", "metrics_representation", ["dataset_id"])
    op.create_index("ix_metrics_representation_computed_at", "metrics_representation", ["computed_at"])
    op.create_index(
        "ix_metrics_rep_lookup",
        "metrics_representation",
        ["tenant_id", "dataset_id", "department"],
    )

    # ── metrics_promotion_gap ──────────────────────────────────────────────
    op.create_table(
        "metrics_promotion_gap",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("datasets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department", sa.String(255), nullable=True),
        sa.Column("job_level", sa.String(64), nullable=True),
        sa.Column("dimension", sa.String(32), nullable=False),
        sa.Column("group_key", sa.String(128), nullable=False),
        sa.Column("group_size", sa.Integer(), nullable=False),
        sa.Column("value", sa.Float(), nullable=True),
        sa.Column("reference_value", sa.Float(), nullable=True),
        sa.Column("details", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_metrics_promotion_gap_id", "metrics_promotion_gap", ["id"])
    op.create_index("ix_metrics_promotion_gap_tenant_id", "metrics_promotion_gap", ["tenant_id"])
    op.create_index("ix_metrics_promotion_gap_dataset_id", "metrics_promotion_gap", ["dataset_id"])
    op.create_index("ix_metrics_promotion_gap_computed_at", "metrics_promotion_gap", ["computed_at"])
    op.create_index(
        "ix_metrics_promo_lookup",
        "metrics_promotion_gap",
        ["tenant_id", "dataset_id", "department"],
    )

    # ── metrics_pay_gap ────────────────────────────────────────────────────
    op.create_table(
        "metrics_pay_gap",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("datasets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department", sa.String(255), nullable=True),
        sa.Column("job_level", sa.String(64), nullable=True),
        sa.Column("dimension", sa.String(32), nullable=False),
        sa.Column("group_key", sa.String(128), nullable=False),
        sa.Column("group_size", sa.Integer(), nullable=False),
        sa.Column("value", sa.Float(), nullable=True),
        sa.Column("reference_value", sa.Float(), nullable=True),
        sa.Column("details", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_metrics_pay_gap_id", "metrics_pay_gap", ["id"])
    op.create_index("ix_metrics_pay_gap_tenant_id", "metrics_pay_gap", ["tenant_id"])
    op.create_index("ix_metrics_pay_gap_dataset_id", "metrics_pay_gap", ["dataset_id"])
    op.create_index("ix_metrics_pay_gap_computed_at", "metrics_pay_gap", ["computed_at"])
    op.create_index(
        "ix_metrics_pay_lookup",
        "metrics_pay_gap",
        ["tenant_id", "dataset_id", "department"],
    )

    # ── metrics_attrition ──────────────────────────────────────────────────
    op.create_table(
        "metrics_attrition",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "dataset_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("datasets.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("department", sa.String(255), nullable=True),
        sa.Column("job_level", sa.String(64), nullable=True),
        sa.Column("dimension", sa.String(32), nullable=False),
        sa.Column("group_key", sa.String(128), nullable=False),
        sa.Column("group_size", sa.Integer(), nullable=False),
        sa.Column("value", sa.Float(), nullable=True),
        sa.Column("reference_value", sa.Float(), nullable=True),
        sa.Column("details", postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "computed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_metrics_attrition_id", "metrics_attrition", ["id"])
    op.create_index("ix_metrics_attrition_tenant_id", "metrics_attrition", ["tenant_id"])
    op.create_index("ix_metrics_attrition_dataset_id", "metrics_attrition", ["dataset_id"])
    op.create_index("ix_metrics_attrition_computed_at", "metrics_attrition", ["computed_at"])
    op.create_index(
        "ix_metrics_att_lookup",
        "metrics_attrition",
        ["tenant_id", "dataset_id", "department"],
    )


def downgrade() -> None:
    op.drop_table("metrics_attrition")
    op.drop_table("metrics_pay_gap")
    op.drop_table("metrics_promotion_gap")
    op.drop_table("metrics_representation")
