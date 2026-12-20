"""Extend repayments for collection, verification and allocation workflows."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "o1p2q3r4s5t6"
down_revision: Union[str, Sequence[str], None] = "n0o1p2q3r4s5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add(table: str, name: str, column: sa.Column) -> None:
    inspector = sa.inspect(op.get_bind())
    if name not in {item["name"] for item in inspector.get_columns(table)}:
        op.add_column(table, column)


def upgrade() -> None:
    _add("loans", "repayment_frequency", sa.Column("repayment_frequency", sa.String(20), nullable=False, server_default="monthly"))
    _add("loan_installments", "fee_due", sa.Column("fee_due", sa.Numeric(14, 2), nullable=False, server_default="0"))
    _add("loan_installments", "penalty_due", sa.Column("penalty_due", sa.Numeric(14, 2), nullable=False, server_default="0"))
    _add("loan_installments", "fee_paid", sa.Column("fee_paid", sa.Numeric(14, 2), nullable=False, server_default="0"))
    _add("loan_installments", "penalty_paid", sa.Column("penalty_paid", sa.Numeric(14, 2), nullable=False, server_default="0"))
    _add("loan_installments", "paid_at", sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True))
    repayment_columns = [
        ("fee_allocated", sa.Numeric(14, 2), "0"),
        ("penalty_allocated", sa.Numeric(14, 2), "0"),
        ("unallocated_amount", sa.Numeric(14, 2), "0"),
        ("payment_method", sa.String(30), "cash"),
        ("payment_date", sa.String(10), ""),
        ("transaction_reference", sa.String(120), None),
        ("narration", sa.Text(), ""),
        ("branch", sa.String(120), None),
        ("collection_agent_id", sa.Integer(), None),
        ("verification_status", sa.String(30), "confirmed"),
        ("verified_by_id", sa.Integer(), None),
        ("verified_at", sa.DateTime(timezone=True), None),
        ("rejection_reason", sa.Text(), None),
        ("receipt_reference", sa.String(60), None),
        ("reversed_at", sa.DateTime(timezone=True), None),
        ("reversal_reason", sa.Text(), None),
    ]
    for name, type_, default in repayment_columns:
        _add("repayments", name, sa.Column(name, type_, nullable=True if default is None else False, server_default=default))
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "repayment_allocations" not in tables:
        op.create_table(
            "repayment_allocations",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("repayment_id", sa.Integer(), sa.ForeignKey("repayments.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("installment_id", sa.Integer(), sa.ForeignKey("loan_installments.id", ondelete="SET NULL"), nullable=True),
            sa.Column("principal_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("interest_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("fee_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("penalty_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_repayment_allocations_repayment_id", "repayment_allocations", ["repayment_id"])
        op.create_index("ix_repayment_allocations_installment_id", "repayment_allocations", ["installment_id"])
    if "unapplied_credits" not in tables:
        op.create_table(
            "unapplied_credits",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="SET NULL"), nullable=True),
            sa.Column("repayment_id", sa.Integer(), sa.ForeignKey("repayments.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("amount", sa.Numeric(14, 2), nullable=False),
            sa.Column("amount_applied", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("status", sa.String(24), nullable=False, server_default="available"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_unapplied_credits_customer_id", "unapplied_credits", ["customer_id"])
        op.create_index("ix_unapplied_credits_loan_id", "unapplied_credits", ["loan_id"])
        op.create_index("ix_unapplied_credits_repayment_id", "unapplied_credits", ["repayment_id"])
        op.create_index("ix_unapplied_credits_status", "unapplied_credits", ["status"])


def downgrade() -> None:
    op.drop_table("unapplied_credits")
    op.drop_table("repayment_allocations")
    for name in ("reversal_reason", "reversed_at", "receipt_reference", "rejection_reason", "verified_at", "verified_by_id", "verification_status", "collection_agent_id", "branch", "narration", "transaction_reference", "payment_date", "payment_method", "unallocated_amount", "penalty_allocated", "fee_allocated"):
        op.drop_column("repayments", name)
    for name in ("paid_at", "penalty_paid", "fee_paid", "penalty_due", "fee_due"):
        op.drop_column("loan_installments", name)
    op.drop_column("loans", "repayment_frequency")
