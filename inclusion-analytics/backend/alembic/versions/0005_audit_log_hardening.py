"""audit log hardening: request_id, user_agent, outcome, details + append-only triggers

Revision ID: 0005_audit_log_hardening
Revises: 0004_alert_engine_tables
Create Date: 2026-11-16 18:30:00.000000
"""
from __future__ import annotations

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "0005_audit_log_hardening"
down_revision: Union[str, None] = "0004_alert_engine_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Add Hardening Columns ───────────────────────────────────────────
    with op.batch_alter_table("audit_log") as batch_op:
        batch_op.add_column(sa.Column("request_id", sa.String(64), nullable=True))
        batch_op.add_column(sa.Column("user_agent", sa.String(512), nullable=True))
        batch_op.add_column(
            sa.Column(
                "outcome",
                sa.String(16),
                server_default="success",
                nullable=False,
            )
        )
        batch_op.add_column(sa.Column("details", sa.JSON(), nullable=True))
        batch_op.create_index("ix_audit_log_request_id", ["request_id"])
        batch_op.create_index("ix_audit_log_outcome", ["outcome"])

    # ── 2. DB-Level Triggers to Enforce Append-Only ─────────────────────────
    bind = op.get_bind()
    dialect = bind.dialect.name

    if dialect == "sqlite":
        op.execute(
            """
            CREATE TRIGGER IF NOT EXISTS trg_audit_log_no_update
            BEFORE UPDATE ON audit_log
            BEGIN
                SELECT RAISE(ABORT, 'audit_log is append-only: updates are prohibited');
            END;
            """
        )
        op.execute(
            """
            CREATE TRIGGER IF NOT EXISTS trg_audit_log_no_delete
            BEFORE DELETE ON audit_log
            BEGIN
                SELECT RAISE(ABORT, 'audit_log is append-only: deletes are prohibited');
            END;
            """
        )
    elif dialect == "postgresql":
        op.execute(
            """
            CREATE OR REPLACE FUNCTION audit_log_block_mutation()
            RETURNS TRIGGER AS $$
            BEGIN
                RAISE EXCEPTION 'audit_log is append-only: mutations are prohibited';
            END;
            $$ LANGUAGE plpgsql;
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_audit_log_no_update
            BEFORE UPDATE ON audit_log
            FOR EACH ROW
            EXECUTE FUNCTION audit_log_block_mutation();
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_audit_log_no_delete
            BEFORE DELETE ON audit_log
            FOR EACH ROW
            EXECUTE FUNCTION audit_log_block_mutation();
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    dialect = bind.dialect.name

    if dialect == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS trg_audit_log_no_update;")
        op.execute("DROP TRIGGER IF EXISTS trg_audit_log_no_delete;")
    elif dialect == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS trg_audit_log_no_update ON audit_log;")
        op.execute("DROP TRIGGER IF EXISTS trg_audit_log_no_delete ON audit_log;")
        op.execute("DROP FUNCTION IF EXISTS audit_log_block_mutation;")

    with op.batch_alter_table("audit_log") as batch_op:
        batch_op.drop_index("ix_audit_log_outcome")
        batch_op.drop_index("ix_audit_log_request_id")
        batch_op.drop_column("details")
        batch_op.drop_column("outcome")
        batch_op.drop_column("user_agent")
        batch_op.drop_column("request_id")

