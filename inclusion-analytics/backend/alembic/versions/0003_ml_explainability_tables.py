"""ml explainability tables: predictions, explanations, model_registry, global_importance

Revision ID: 0003_ml_explainability_tables
Revises: 0002_metrics_tables
Create Date: 2026-11-15 01:50:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

revision: str = "0003_ml_explainability_tables"
down_revision: Union[str, None] = "0002_metrics_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Optional: Add settings column to tenants if not exists ─────────────
    try:
        op.add_column(
            "tenants",
            sa.Column("settings", sa.JSON(), nullable=True, server_default="{}"),
        )
    except Exception:
        pass

    # ── predictions ────────────────────────────────────────────────────────
    op.create_table(
        "predictions",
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
        sa.Column("employee_ref", sa.String(128), nullable=False),
        sa.Column("model_name", sa.String(128), nullable=False),
        sa.Column("model_version", sa.String(64), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("risk_band", sa.String(32), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_predictions_tenant_dataset_risk",
        "predictions",
        ["tenant_id", "dataset_id", "risk_band"],
    )
    op.create_index(
        "ix_predictions_tenant_employee",
        "predictions",
        ["tenant_id", "employee_ref"],
    )
    op.create_index("ix_predictions_tenant_id", "predictions", ["tenant_id"])
    op.create_index("ix_predictions_dataset_id", "predictions", ["dataset_id"])
    op.create_index("ix_predictions_employee_ref", "predictions", ["employee_ref"])

    # ── explanations ───────────────────────────────────────────────────────
    op.create_table(
        "explanations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "prediction_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("predictions.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("base_value", sa.Float(), nullable=False),
        sa.Column("top_factors", sa.JSON(), nullable=False),
        sa.Column("waterfall", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_explanations_tenant_id", "explanations", ["tenant_id"])
    op.create_index("ix_explanations_prediction_id", "explanations", ["prediction_id"])

    # ── model_registry ─────────────────────────────────────────────────────
    op.create_table(
        "model_registry",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False),
        sa.Column("version", sa.String(64), nullable=False, unique=True),
        sa.Column("metrics", sa.JSON(), nullable=False),
        sa.Column("threshold", sa.JSON(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, default=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_model_registry_version", "model_registry", ["version"])

    # ── global_importance ──────────────────────────────────────────────────
    op.create_table(
        "global_importance",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("model_version", sa.String(64), nullable=False),
        sa.Column("items", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_global_importance_version", "global_importance", ["model_version"])


def downgrade() -> None:
    op.drop_table("global_importance")
    op.drop_table("model_registry")
    op.drop_table("explanations")
    op.drop_table("predictions")

