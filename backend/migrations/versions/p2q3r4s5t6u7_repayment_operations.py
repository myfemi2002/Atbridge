"""Add bulk repayment, collection and reconciliation operations."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "p2q3r4s5t6u7"
down_revision: Union[str, Sequence[str], None] = "o1p2q3r4s5t6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _table_exists(name: str) -> bool:
    return name in set(sa.inspect(op.get_bind()).get_table_names())


def _index(table: str, name: str, columns: list[str]) -> None:
    if name not in {item["name"] for item in sa.inspect(op.get_bind()).get_indexes(table)}:
        op.create_index(name, table, columns)


def upgrade() -> None:
    if not _table_exists("repayment_imports"):
        op.create_table(
            "repayment_imports",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("reference", sa.String(50), nullable=False, unique=True),
            sa.Column("filename", sa.String(255), nullable=False),
            sa.Column("file_type", sa.String(20), nullable=False, server_default="csv"),
            sa.Column("source", sa.String(40), nullable=False, server_default="bulk_upload"),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
            sa.Column("total_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("valid_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("invalid_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("duplicate_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("posted_rows", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("total_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("valid_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("error_report_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        )
        _index("repayment_imports", "ix_repayment_imports_reference", ["reference"])
        _index("repayment_imports", "ix_repayment_imports_status", ["status"])
        _index("repayment_imports", "ix_repayment_imports_created_at", ["created_at"])
    if not _table_exists("repayment_import_rows"):
        op.create_table(
            "repayment_import_rows",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("import_id", sa.Integer(), sa.ForeignKey("repayment_imports.id", ondelete="CASCADE"), nullable=False),
            sa.Column("row_number", sa.Integer(), nullable=False),
            sa.Column("customer_reference", sa.String(80), nullable=True),
            sa.Column("loan_reference", sa.String(40), nullable=False),
            sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="SET NULL"), nullable=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("payment_date", sa.String(10), nullable=True),
            sa.Column("payment_method", sa.String(30), nullable=False, server_default="bank_transfer"),
            sa.Column("transaction_reference", sa.String(120), nullable=True),
            sa.Column("employer_reference", sa.String(120), nullable=True),
            sa.Column("agent_reference", sa.String(120), nullable=True),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("narration", sa.Text(), nullable=False, server_default=""),
            sa.Column("status", sa.String(30), nullable=False, server_default="valid"),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("repayment_id", sa.Integer(), sa.ForeignKey("repayments.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("import_id", "row_number", name="uq_repayment_import_row"),
        )
        for name, columns in (
            ("ix_repayment_import_rows_import_id", ["import_id"]),
            ("ix_repayment_import_rows_loan_reference", ["loan_reference"]),
            ("ix_repayment_import_rows_loan_id", ["loan_id"]),
            ("ix_repayment_import_rows_customer_id", ["customer_id"]),
            ("ix_repayment_import_rows_transaction_reference", ["transaction_reference"]),
            ("ix_repayment_import_rows_status", ["status"]),
        ):
            _index("repayment_import_rows", name, columns)
    if not _table_exists("collection_assignments"):
        op.create_table(
            "collection_assignments",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("agent_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=True),
            sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="RESTRICT"), nullable=True),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("collection_area", sa.String(160), nullable=True),
            sa.Column("expected_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("status", sa.String(24), nullable=False, server_default="active"),
            sa.Column("assigned_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("effective_date", sa.String(10), nullable=True),
            sa.Column("end_date", sa.String(10), nullable=True),
            sa.Column("reassignment_reason", sa.Text(), nullable=True),
        )
        for name, columns in (("ix_collection_assignments_agent_id", ["agent_id"]), ("ix_collection_assignments_customer_id", ["customer_id"]), ("ix_collection_assignments_loan_id", ["loan_id"]), ("ix_collection_assignments_status", ["status"])):
            _index("collection_assignments", name, columns)
    if not _table_exists("agent_remittances"):
        op.create_table(
            "agent_remittances",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("reference", sa.String(50), nullable=False, unique=True),
            sa.Column("agent_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("collection_period_start", sa.String(10), nullable=True),
            sa.Column("collection_period_end", sa.String(10), nullable=True),
            sa.Column("total_collections", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("amount_remitted", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("remittance_date", sa.String(10), nullable=False),
            sa.Column("payment_method", sa.String(30), nullable=False, server_default="bank_transfer"),
            sa.Column("receiving_account", sa.String(120), nullable=True),
            sa.Column("transaction_reference", sa.String(120), nullable=True),
            sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
            sa.Column("discrepancy_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("verified_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        for name, columns in (("ix_agent_remittances_reference", ["reference"]), ("ix_agent_remittances_agent_id", ["agent_id"]), ("ix_agent_remittances_status", ["status"]), ("ix_agent_remittances_created_at", ["created_at"])):
            _index("agent_remittances", name, columns)
    if not _table_exists("repayment_reconciliations"):
        op.create_table(
            "repayment_reconciliations",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("reference", sa.String(50), nullable=False, unique=True),
            sa.Column("channel", sa.String(30), nullable=False),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("receiving_account", sa.String(120), nullable=True),
            sa.Column("period_start", sa.String(10), nullable=False),
            sa.Column("period_end", sa.String(10), nullable=False),
            sa.Column("expected_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("received_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("matched_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("unmatched_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("status", sa.String(30), nullable=False, server_default="unreconciled"),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        for name, columns in (("ix_repayment_reconciliations_reference", ["reference"]), ("ix_repayment_reconciliations_channel", ["channel"]), ("ix_repayment_reconciliations_status", ["status"]), ("ix_repayment_reconciliations_created_at", ["created_at"])):
            _index("repayment_reconciliations", name, columns)
    if not _table_exists("employer_remittances"):
        op.create_table(
            "employer_remittances",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("reference", sa.String(50), nullable=False, unique=True),
            sa.Column("employer_reference", sa.String(160), nullable=False),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("remittance_date", sa.String(10), nullable=False),
            sa.Column("amount_received", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("amount_allocated", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("unallocated_amount", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("transaction_reference", sa.String(120), nullable=True),
            sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
            sa.Column("notes", sa.Text(), nullable=False, server_default=""),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("verified_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        for name, columns in (("ix_employer_remittances_reference", ["reference"]), ("ix_employer_remittances_employer_reference", ["employer_reference"]), ("ix_employer_remittances_status", ["status"]), ("ix_employer_remittances_created_at", ["created_at"])):
            _index("employer_remittances", name, columns)
    if not _table_exists("repayment_settings"):
        op.create_table(
            "repayment_settings",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("key", sa.String(80), nullable=False, unique=True),
            sa.Column("value_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        _index("repayment_settings", "ix_repayment_settings_key", ["key"])


def downgrade() -> None:
    for name in ("repayment_settings", "employer_remittances", "repayment_reconciliations", "agent_remittances", "collection_assignments", "repayment_import_rows", "repayment_imports"):
        if _table_exists(name):
            op.drop_table(name)
