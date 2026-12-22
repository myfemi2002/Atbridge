"""Add database-backed overdue loan recovery cases and activities."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "u7v8w9x0y1z2"
down_revision: Union[str, Sequence[str], None] = "t6u7v8w9x0y1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "recovery_cases",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(50), nullable=False),
        sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("branch", sa.String(120), nullable=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="open"),
        sa.Column("assigned_officer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_reason", sa.Text(), nullable=True),
        sa.UniqueConstraint("reference"),
    )
    op.create_index("ix_recovery_cases_loan_id", "recovery_cases", ["loan_id"])
    op.create_index("ix_recovery_cases_customer_id", "recovery_cases", ["customer_id"])
    op.create_index("ix_recovery_cases_branch", "recovery_cases", ["branch"])
    op.create_index("ix_recovery_cases_status", "recovery_cases", ["status"])
    op.create_index("ix_recovery_cases_assigned_officer_id", "recovery_cases", ["assigned_officer_id"])
    op.create_index("ix_recovery_cases_opened_at", "recovery_cases", ["opened_at"])

    op.create_table(
        "recovery_activities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("case_id", sa.Integer(), sa.ForeignKey("recovery_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("activity_type", sa.String(40), nullable=False, server_default="note"),
        sa.Column("outcome", sa.String(80), nullable=True),
        sa.Column("remarks", sa.Text(), nullable=False, server_default=""),
        sa.Column("next_follow_up_date", sa.String(10), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_recovery_activities_case_id", "recovery_activities", ["case_id"])
    op.create_index("ix_recovery_activities_created_at", "recovery_activities", ["created_at"])

    op.create_table(
        "recovery_promises",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("case_id", sa.Integer(), sa.ForeignKey("recovery_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("promised_amount", sa.Numeric(14, 2), nullable=False),
        sa.Column("promised_date", sa.String(10), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("remarks", sa.Text(), nullable=False, server_default=""),
        sa.Column("recorded_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("fulfilled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_recovery_promises_case_id", "recovery_promises", ["case_id"])
    op.create_index("ix_recovery_promises_loan_id", "recovery_promises", ["loan_id"])
    op.create_index("ix_recovery_promises_promised_date", "recovery_promises", ["promised_date"])
    op.create_index("ix_recovery_promises_status", "recovery_promises", ["status"])
    op.create_index("ix_recovery_promises_created_at", "recovery_promises", ["created_at"])


def downgrade() -> None:
    op.drop_table("recovery_promises")
    op.drop_table("recovery_activities")
    op.drop_table("recovery_cases")
