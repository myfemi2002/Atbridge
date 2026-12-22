"""Add configurable accounting, bank reconciliation and control records."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy import inspect


revision: str = "w9x0y1z2a3b4"
down_revision: Union[str, Sequence[str], None] = "v8w9x0y1z2a3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    if "document_type" not in {column["name"] for column in inspector.get_columns("offer_letter_templates")}:
        op.add_column("offer_letter_templates", sa.Column("document_type", sa.String(40), nullable=False, server_default="offer_letter"))
    if "ix_offer_letter_templates_document_type" not in {index["name"] for index in inspector.get_indexes("offer_letter_templates")}:
        op.create_index("ix_offer_letter_templates_document_type", "offer_letter_templates", ["document_type"])
    for table, columns in {
        "ledger_accounts": [
            sa.Column("parent_id", sa.Integer(), sa.ForeignKey("ledger_accounts.id", name="fk_ledger_accounts_parent_id", ondelete="SET NULL"), nullable=True),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("normal_balance", sa.String(10), nullable=False, server_default="debit"),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("posting_allowed", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        ],
        "journal_entries": [
            sa.Column("status", sa.String(24), nullable=False, server_default="posted"),
            sa.Column("posting_date", sa.String(10), nullable=True),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id", name="fk_journal_entries_approved_by_id", ondelete="SET NULL"), nullable=True),
            sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        ],
    }.items():
        existing_columns = {column["name"] for column in inspector.get_columns(table)}
        with op.batch_alter_table(table) as batch:
            for column in columns:
                if column.name not in existing_columns:
                    batch.add_column(column)
    op.create_index("ix_ledger_accounts_parent_id", "ledger_accounts", ["parent_id"])
    op.create_index("ix_ledger_accounts_branch", "ledger_accounts", ["branch"])
    op.create_index("ix_ledger_accounts_active", "ledger_accounts", ["active"])
    for name, table, column in [
        ("ix_journal_entries_status", "journal_entries", "status"),
        ("ix_journal_entries_posting_date", "journal_entries", "posting_date"),
        ("ix_journal_entries_branch", "journal_entries", "branch"),
    ]:
        op.create_index(name, table, [column])

    op.create_table("accounting_periods",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(20), nullable=False, unique=True),
        sa.Column("year", sa.Integer(), nullable=False), sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("starts_on", sa.String(10), nullable=False), sa.Column("ends_on", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="open"),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True), sa.Column("closed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_accounting_periods_reference", "accounting_periods", ["reference"])
    op.create_index("ix_accounting_periods_status", "accounting_periods", ["status"])

    op.create_table("accounting_mappings",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("event_key", sa.String(80), nullable=False), sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("debit_account_id", sa.Integer(), sa.ForeignKey("ledger_accounts.id", ondelete="RESTRICT"), nullable=False), sa.Column("credit_account_id", sa.Integer(), sa.ForeignKey("ledger_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"), sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("event_key", "version", name="uq_accounting_mapping_version"))
    op.create_index("ix_accounting_mappings_event_key", "accounting_mappings", ["event_key"])
    op.create_index("ix_accounting_mappings_status", "accounting_mappings", ["status"])

    op.create_table("bank_accounts",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(40), nullable=False, unique=True), sa.Column("name", sa.String(120), nullable=False), sa.Column("bank_name", sa.String(120), nullable=False),
        sa.Column("masked_account_number", sa.String(40), nullable=False), sa.Column("account_type", sa.String(30), nullable=False, server_default="bank"), sa.Column("branch", sa.String(120), nullable=True),
        sa.Column("ledger_account_id", sa.Integer(), sa.ForeignKey("ledger_accounts.id", ondelete="RESTRICT"), nullable=False), sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_bank_accounts_reference", "bank_accounts", ["reference"]); op.create_index("ix_bank_accounts_branch", "bank_accounts", ["branch"]); op.create_index("ix_bank_accounts_active", "bank_accounts", ["active"])

    op.create_table("bank_statement_imports",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(50), nullable=False, unique=True), sa.Column("bank_account_id", sa.Integer(), sa.ForeignKey("bank_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False), sa.Column("statement_period_start", sa.String(10), nullable=True), sa.Column("statement_period_end", sa.String(10), nullable=True), sa.Column("status", sa.String(24), nullable=False, server_default="validated"),
        sa.Column("total_records", sa.Integer(), nullable=False, server_default="0"), sa.Column("valid_records", sa.Integer(), nullable=False, server_default="0"), sa.Column("duplicate_records", sa.Integer(), nullable=False, server_default="0"), sa.Column("invalid_records", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("uploaded_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_bank_statement_imports_reference", "bank_statement_imports", ["reference"]); op.create_index("ix_bank_statement_imports_bank_account_id", "bank_statement_imports", ["bank_account_id"]); op.create_index("ix_bank_statement_imports_status", "bank_statement_imports", ["status"])

    op.create_table("bank_statement_transactions",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("import_id", sa.Integer(), sa.ForeignKey("bank_statement_imports.id", ondelete="CASCADE"), nullable=False), sa.Column("transaction_date", sa.String(10), nullable=False), sa.Column("value_date", sa.String(10), nullable=True),
        sa.Column("transaction_reference", sa.String(160), nullable=True), sa.Column("description", sa.Text(), nullable=False, server_default=""), sa.Column("debit_amount", sa.Numeric(14, 2), nullable=False, server_default="0"), sa.Column("credit_amount", sa.Numeric(14, 2), nullable=False, server_default="0"), sa.Column("amount", sa.Numeric(14, 2), nullable=False, server_default="0"), sa.Column("running_balance", sa.Numeric(14, 2), nullable=True),
        sa.Column("fingerprint", sa.String(64), nullable=False), sa.Column("status", sa.String(24), nullable=False, server_default="unmatched"), sa.Column("duplicate_of_id", sa.Integer(), sa.ForeignKey("bank_statement_transactions.id", ondelete="SET NULL"), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("import_id", "fingerprint", name="uq_bank_statement_import_fingerprint"))
    op.create_index("ix_bank_statement_transactions_import_id", "bank_statement_transactions", ["import_id"]); op.create_index("ix_bank_statement_transactions_transaction_date", "bank_statement_transactions", ["transaction_date"]); op.create_index("ix_bank_statement_transactions_transaction_reference", "bank_statement_transactions", ["transaction_reference"]); op.create_index("ix_bank_statement_transactions_fingerprint", "bank_statement_transactions", ["fingerprint"]); op.create_index("ix_bank_statement_transactions_status", "bank_statement_transactions", ["status"])

    op.create_table("reconciliation_matches",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("bank_transaction_id", sa.Integer(), sa.ForeignKey("bank_statement_transactions.id", ondelete="RESTRICT"), nullable=False), sa.Column("source_type", sa.String(40), nullable=False), sa.Column("source_id", sa.String(80), nullable=False), sa.Column("match_type", sa.String(30), nullable=False), sa.Column("confidence", sa.String(24), nullable=False, server_default="possible"), sa.Column("allocated_amount", sa.Numeric(14, 2), nullable=False, server_default="0"), sa.Column("status", sa.String(24), nullable=False, server_default="suggested"), sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True), sa.Column("notes", sa.Text(), nullable=False, server_default=""), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_reconciliation_matches_bank_transaction_id", "reconciliation_matches", ["bank_transaction_id"]); op.create_index("ix_reconciliation_matches_source_type", "reconciliation_matches", ["source_type"]); op.create_index("ix_reconciliation_matches_source_id", "reconciliation_matches", ["source_id"]); op.create_index("ix_reconciliation_matches_status", "reconciliation_matches", ["status"])

    op.create_table("refund_requests",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(50), nullable=False, unique=True), sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="SET NULL"), nullable=True), sa.Column("repayment_id", sa.Integer(), sa.ForeignKey("repayments.id", ondelete="SET NULL"), nullable=True), sa.Column("amount", sa.Numeric(14, 2), nullable=False), sa.Column("status", sa.String(32), nullable=False, server_default="identified"), sa.Column("reason", sa.Text(), nullable=False, server_default=""), sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("payment_reference", sa.String(120), nullable=True), sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_refund_requests_reference", "refund_requests", ["reference"]); op.create_index("ix_refund_requests_customer_id", "refund_requests", ["customer_id"]); op.create_index("ix_refund_requests_loan_id", "refund_requests", ["loan_id"]); op.create_index("ix_refund_requests_status", "refund_requests", ["status"])

    op.create_table("collateral_release_requests",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(50), nullable=False, unique=True), sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="RESTRICT"), nullable=False), sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("status", sa.String(32), nullable=False, server_default="pending_release"), sa.Column("reason", sa.Text(), nullable=False, server_default=""), sa.Column("supporting_documents_json", sa.Text(), nullable=False, server_default="[]"), sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_collateral_release_requests_reference", "collateral_release_requests", ["reference"]); op.create_index("ix_collateral_release_requests_loan_id", "collateral_release_requests", ["loan_id"]); op.create_index("ix_collateral_release_requests_status", "collateral_release_requests", ["status"])

    op.create_table("settlement_quotations",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(50), nullable=False, unique=True), sa.Column("settlement_request_id", sa.Integer(), sa.ForeignKey("settlement_requests.id", ondelete="RESTRICT"), nullable=False), sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="RESTRICT"), nullable=False), sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("status", sa.String(24), nullable=False, server_default="draft"), sa.Column("proposed_settlement_date", sa.String(10), nullable=False), sa.Column("expires_at", sa.String(10), nullable=True), sa.Column("amount", sa.Numeric(14, 2), nullable=False, server_default="0"), sa.Column("snapshot_json", sa.Text(), nullable=False, server_default="{}"), sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("accepted_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True), sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_settlement_quotations_reference", "settlement_quotations", ["reference"]); op.create_index("ix_settlement_quotations_settlement_request_id", "settlement_quotations", ["settlement_request_id"]); op.create_index("ix_settlement_quotations_loan_id", "settlement_quotations", ["loan_id"]); op.create_index("ix_settlement_quotations_status", "settlement_quotations", ["status"])

    op.create_table("settlement_policies",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("product_id", sa.Integer(), sa.ForeignKey("loan_products.id", ondelete="CASCADE"), nullable=False), sa.Column("version", sa.Integer(), nullable=False, server_default="1"), sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("eligibility", sa.String(40), nullable=False, server_default="not_configured"), sa.Column("calculation_method", sa.String(40), nullable=False, server_default="contractual_balance"), sa.Column("future_interest_treatment", sa.String(40), nullable=False, server_default="not_configured"), sa.Column("rebate_percent", sa.Numeric(8, 4), nullable=False, server_default="0"), sa.Column("settlement_charge", sa.Numeric(14, 2), nullable=False, server_default="0"), sa.Column("waiver_approval_required", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("quotation_validity_days", sa.Integer(), nullable=False, server_default="0"), sa.Column("approval_required", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("rules_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True), sa.UniqueConstraint("product_id", "version", name="uq_settlement_policy_version"))
    op.create_index("ix_settlement_policies_product_id", "settlement_policies", ["product_id"]); op.create_index("ix_settlement_policies_status", "settlement_policies", ["status"])
    existing_columns = {column["name"] for column in inspector.get_columns("settlement_documents")}
    with op.batch_alter_table("settlement_documents") as batch:
        for column in [
            sa.Column("storage_name", sa.String(255), nullable=True),
            sa.Column("mime_type", sa.String(80), nullable=False, server_default="application/pdf"),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("offer_letter_templates.id", name="fk_settlement_documents_template_id", ondelete="SET NULL"), nullable=True),
            sa.Column("template_version", sa.Integer(), nullable=True),
        ]:
            if column.name not in existing_columns:
                batch.add_column(column)


def downgrade() -> None:
    op.drop_table("settlement_quotations")
    op.drop_table("collateral_release_requests")
    op.drop_table("refund_requests")
    op.drop_table("reconciliation_matches")
    op.drop_table("bank_statement_transactions")
    op.drop_table("bank_statement_imports")
    op.drop_table("bank_accounts")
    op.drop_table("accounting_mappings")
    op.drop_table("accounting_periods")
    op.drop_table("settlement_policies")
    for name, table in [("ix_journal_entries_branch", "journal_entries"), ("ix_journal_entries_posting_date", "journal_entries"), ("ix_journal_entries_status", "journal_entries"), ("ix_ledger_accounts_active", "ledger_accounts"), ("ix_ledger_accounts_branch", "ledger_accounts"), ("ix_ledger_accounts_parent_id", "ledger_accounts")]:
        op.drop_index(name, table_name=table)
    for table, columns in {"journal_entries": ["posted_at", "approved_by_id", "branch", "posting_date", "status"], "ledger_accounts": ["active", "posting_allowed", "branch", "normal_balance", "description", "parent_id"], "offer_letter_templates": ["document_type"]}.items():
        for column in columns:
            op.drop_column(table, column)
    for column in ["template_version", "template_id", "mime_type", "storage_name"]:
        op.drop_column("settlement_documents", column)
