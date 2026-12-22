"""Add immutable loan settlement records and early settlement requests."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "v8w9x0y1z2a3"
down_revision: Union[str, Sequence[str], None] = "u7v8w9x0y1z2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "loan_settlements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(50), nullable=False),
        sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("settlement_type", sa.String(32), nullable=False, server_default="normal"),
        sa.Column("status", sa.String(24), nullable=False, server_default="settled"),
        sa.Column("settlement_date", sa.String(10), nullable=False),
        sa.Column("original_principal", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("principal_repaid", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("interest_repaid", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("fees_repaid", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("penalties_repaid", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("total_repaid", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("excess_payment", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("outstanding_balance", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("statement_status", sa.String(24), nullable=False, server_default="available"),
        sa.Column("clearance_status", sa.String(24), nullable=False, server_default="not_configured"),
        sa.Column("validation_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("calculation_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("finalized_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reopened_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reopened_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("reference"),
    )
    for name, columns in {
        "ix_loan_settlements_reference": ["reference"],
        "ix_loan_settlements_loan_id": ["loan_id"],
        "ix_loan_settlements_customer_id": ["customer_id"],
        "ix_loan_settlements_settlement_type": ["settlement_type"],
        "ix_loan_settlements_status": ["status"],
        "ix_loan_settlements_settlement_date": ["settlement_date"],
        "ix_loan_settlements_created_at": ["created_at"],
    }.items():
        op.create_index(name, "loan_settlements", columns)

    op.create_table(
        "settlement_requests",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(50), nullable=False),
        sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("proposed_settlement_date", sa.String(10), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(32), nullable=False, server_default="requested"),
        sa.Column("quoted_amount", sa.Numeric(14, 2), nullable=True),
        sa.Column("quote_expires_at", sa.String(10), nullable=True),
        sa.Column("calculation_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("reference"),
    )
    for name, columns in {
        "ix_settlement_requests_reference": ["reference"],
        "ix_settlement_requests_loan_id": ["loan_id"],
        "ix_settlement_requests_customer_id": ["customer_id"],
        "ix_settlement_requests_status": ["status"],
        "ix_settlement_requests_created_at": ["created_at"],
    }.items():
        op.create_index(name, "settlement_requests", columns)

    op.create_table(
        "settlement_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("settlement_id", sa.Integer(), sa.ForeignKey("loan_settlements.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("reference", sa.String(60), nullable=False),
        sa.Column("document_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="issued"),
        sa.Column("snapshot_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("sha256", sa.String(64), nullable=True),
        sa.Column("generated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("reference"),
    )
    op.create_index("ix_settlement_documents_settlement_id", "settlement_documents", ["settlement_id"])
    op.create_index("ix_settlement_documents_reference", "settlement_documents", ["reference"])
    op.create_index("ix_settlement_documents_document_type", "settlement_documents", ["document_type"])
    op.create_index("ix_settlement_documents_status", "settlement_documents", ["status"])


def downgrade() -> None:
    op.drop_table("settlement_documents")
    op.drop_table("settlement_requests")
    op.drop_table("loan_settlements")
