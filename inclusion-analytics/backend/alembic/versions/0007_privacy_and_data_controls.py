"""privacy and data controls: consents table, tenant deletion status, dataset retention fields

Revision ID: 0007_privacy_and_data_controls
Revises: 0006_security_hardening
Create Date: 2026-11-17 20:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "0007_privacy_and_data_controls"
down_revision: Union[str, None] = "0006_security_hardening"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"

    # ── 1. Create Consents Table ──────────────────────────────────────────
    op.create_table(
        "consents",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column(
            "user_id",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("version", sa.String(32), nullable=False, index=True),
        sa.Column("text_hash", sa.String(64), nullable=False),
        sa.Column(
            "authority_confirmed",
            sa.Boolean(),
            server_default=sa.text("1" if is_sqlite else "true"),
            nullable=False,
        ),
        sa.Column(
            "deidentification_confirmed",
            sa.Boolean(),
            server_default=sa.text("1" if is_sqlite else "true"),
            nullable=False,
        ),
        sa.Column(
            "accepted_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("ip_address", sa.String(64), nullable=True),
    )

    # ── 2. Add Deletion Columns to Tenants ────────────────────────────────
    with op.batch_alter_table("tenants") as batch_op:
        batch_op.add_column(
            sa.Column(
                "deletion_status",
                sa.String(32),
                server_default="active",
                nullable=False,
            )
        )
        batch_op.add_column(
            sa.Column("deletion_requested_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("deletion_scheduled_at", sa.DateTime(timezone=True), nullable=True)
        )

    # ── 3. Add Retention Columns to Datasets ──────────────────────────────
    with op.batch_alter_table("datasets") as batch_op:
        batch_op.add_column(
            sa.Column("retention_until", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column("purged_at", sa.DateTime(timezone=True), nullable=True)
        )

    # ── 4. RLS Policy for Consents on PostgreSQL ──────────────────────────
    if not is_sqlite:
        op.execute("ALTER TABLE consents ENABLE ROW LEVEL SECURITY;")
        op.execute(
            """
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM pg_policies
                    WHERE tablename = 'consents' AND policyname = 'tenant_isolation_policy'
                ) THEN
                    CREATE POLICY tenant_isolation_policy ON consents
                    USING (
                        current_setting('app.tenant_id', true) IS NOT NULL
                        AND tenant_id::text = current_setting('app.tenant_id', true)
                    );
                END IF;
            END
            $$;
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"

    if not is_sqlite:
        op.execute("DROP POLICY IF EXISTS tenant_isolation_policy ON consents;")
        op.execute("ALTER TABLE consents DISABLE ROW LEVEL SECURITY;")

    with op.batch_alter_table("datasets") as batch_op:
        batch_op.drop_column("purged_at")
        batch_op.drop_column("retention_until")

    with op.batch_alter_table("tenants") as batch_op:
        batch_op.drop_column("deletion_scheduled_at")
        batch_op.drop_column("deletion_requested_at")
        batch_op.drop_column("deletion_status")

    op.drop_table("consents")

