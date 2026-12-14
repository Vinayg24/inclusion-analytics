"""add inclusion_reports table

Revision ID: 0010_inclusion_reports
Revises: 0009_uk_gpg_benchmarks
Create Date: 2026-12-08 00:15:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "0010_inclusion_reports"
down_revision: Union[str, None] = "0009_uk_gpg_benchmarks"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "inclusion_reports",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("dataset_id", sa.Uuid(), sa.ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("created_by_user_id", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("period_label", sa.String(128), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="queued", index=True),
        sa.Column("trigger_type", sa.String(32), nullable=False, server_default="on_demand"),
        sa.Column("idempotency_key", sa.String(128), nullable=True, unique=True, index=True),
        sa.Column("data_provenance", sa.String(64), nullable=True),
        sa.Column("sections", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("formats", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("pdf_path", sa.String(512), nullable=True),
        sa.Column("docx_path", sa.String(512), nullable=True),
        sa.Column("suppressed_groups_count", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True, index=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_inclusion_reports_tenant_created",
        "inclusion_reports",
        ["tenant_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_inclusion_reports_tenant_created", table_name="inclusion_reports")
    op.drop_table("inclusion_reports")
