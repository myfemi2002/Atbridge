"""Record customer offer acceptance and immutable accepted documents."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "a6c7d8e9f0b1"
down_revision: Union[str, Sequence[str], None] = "f2b6c8d9e0a1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "loan_offer_acceptances" not in tables:
        op.create_table(
            "loan_offer_acceptances",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("offer_id", sa.Integer(), sa.ForeignKey("loan_offers.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("application_id", sa.Integer(), sa.ForeignKey("loan_applications.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("offer_reference", sa.String(60), nullable=False),
            sa.Column("offer_version", sa.Integer(), nullable=False),
            sa.Column("template_version", sa.String(60), nullable=False),
            sa.Column("original_document_sha256", sa.String(64), nullable=False),
            sa.Column("signature_method", sa.String(24), nullable=False),
            sa.Column("typed_signature", sa.String(160), nullable=True),
            sa.Column("signature_storage_name", sa.String(255), nullable=True),
            sa.Column("acceptance_declaration", sa.Text(), nullable=False),
            sa.Column("acceptance_reference", sa.String(60), nullable=False),
            sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("status", sa.String(24), nullable=False, server_default="accepted"),
            sa.Column("user_agent", sa.String(500), nullable=True),
            sa.UniqueConstraint("offer_id", name="uq_loan_offer_acceptance_offer"),
            sa.UniqueConstraint("acceptance_reference", name="uq_loan_offer_acceptance_reference"),
        )
        op.create_index("ix_loan_offer_acceptances_offer_id", "loan_offer_acceptances", ["offer_id"])
        op.create_index("ix_loan_offer_acceptances_application_id", "loan_offer_acceptances", ["application_id"])
        op.create_index("ix_loan_offer_acceptances_customer_id", "loan_offer_acceptances", ["customer_id"])
        op.create_index("ix_loan_offer_acceptances_acceptance_reference", "loan_offer_acceptances", ["acceptance_reference"])
        op.create_index("ix_loan_offer_acceptances_status", "loan_offer_acceptances", ["status"])
    if "loan_offer_accepted_documents" not in tables:
        op.create_table(
            "loan_offer_accepted_documents",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("acceptance_id", sa.Integer(), sa.ForeignKey("loan_offer_acceptances.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("offer_id", sa.Integer(), sa.ForeignKey("loan_offers.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("storage_name", sa.String(255), nullable=False),
            sa.Column("mime_type", sa.String(120), nullable=False, server_default="application/pdf"),
            sa.Column("sha256", sa.String(64), nullable=False),
            sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("acceptance_id", name="uq_loan_offer_accepted_document_acceptance"),
            sa.UniqueConstraint("storage_name", name="uq_loan_offer_accepted_document_storage"),
        )
        op.create_index("ix_loan_offer_accepted_documents_acceptance_id", "loan_offer_accepted_documents", ["acceptance_id"])
        op.create_index("ix_loan_offer_accepted_documents_offer_id", "loan_offer_accepted_documents", ["offer_id"])


def downgrade() -> None:
    op.drop_table("loan_offer_accepted_documents")
    op.drop_table("loan_offer_acceptances")
