"""security hardening: session family, 2FA, lockout, and PostgreSQL RLS policies

Revision ID: 0006_security_hardening
Revises: 0005_audit_log_hardening
Create Date: 2026-11-17 18:00:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "0006_security_hardening"
down_revision: Union[str, None] = "0005_audit_log_hardening"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TENANT_TABLES = [
    "users",
    "datasets",
    "employees",
    "metrics",
    "alert_thresholds",
    "alerts",
    "audit_log",
    "ml_predictions",
]


def upgrade() -> None:
    bind = op.get_bind()
    is_sqlite = bind.dialect.name == "sqlite"

    # ── 1. Update Sessions Table (Session Family & Metadata) ─────────────────
    with op.batch_alter_table("sessions") as batch_op:
        batch_op.add_column(sa.Column("family_id", sa.Uuid(), nullable=True))
        batch_op.add_column(sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(sa.Column("user_agent", sa.String(512), nullable=True))
        batch_op.add_column(sa.Column("ip_address", sa.String(64), nullable=True))
        batch_op.create_index("ix_sessions_family_id", ["family_id"])

    # Backfill family_id for any existing session rows
    if not is_sqlite:
        op.execute("UPDATE sessions SET family_id = id WHERE family_id IS NULL;")
    else:
        op.execute("UPDATE sessions SET family_id = id WHERE family_id IS NULL;")

    # ── 2. Update Users Table (2FA & Lockout) ───────────────────────────────
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("totp_secret", sa.String(64), nullable=True))
        batch_op.add_column(
            sa.Column(
                "totp_enabled",
                sa.Boolean(),
                server_default=sa.text("0" if is_sqlite else "false"),
                nullable=False,
            )
        )
        batch_op.add_column(sa.Column("totp_recovery_hashes", sa.JSON(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "failed_login_attempts",
                sa.Integer(),
                server_default="0",
                nullable=False,
            )
        )
        batch_op.add_column(sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True))

    # ── 3. Row-Level Security for PostgreSQL ─────────────────────────────────
    if not is_sqlite:
        for table in TENANT_TABLES:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
            op.execute(
                f"""
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM pg_policies
                        WHERE tablename = '{table}' AND policyname = 'tenant_isolation_policy'
                    ) THEN
                        CREATE POLICY tenant_isolation_policy ON {table}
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
        for table in TENANT_TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_policy ON {table};")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("locked_until")
        batch_op.drop_column("failed_login_attempts")
        batch_op.drop_column("totp_recovery_hashes")
        batch_op.drop_column("totp_enabled")
        batch_op.drop_column("totp_secret")

    with op.batch_alter_table("sessions") as batch_op:
        batch_op.drop_index("ix_sessions_family_id")
        batch_op.drop_column("ip_address")
        batch_op.drop_column("user_agent")
        batch_op.drop_column("last_used_at")
        batch_op.drop_column("family_id")

