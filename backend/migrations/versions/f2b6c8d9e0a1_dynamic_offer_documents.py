"""Store immutable generated loan-offer documents."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "f2b6c8d9e0a1"
down_revision: Union[str, Sequence[str], None] = "e4a7b9c2d1f0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "loan_offer_documents" in inspector.get_table_names():
        return
    op.create_table(
        "loan_offer_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("offer_id", sa.Integer(), sa.ForeignKey("loan_offers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("application_id", sa.Integer(), sa.ForeignKey("loan_applications.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("offer_version", sa.Integer(), nullable=False),
        sa.Column("offer_reference", sa.String(length=60), nullable=False),
        sa.Column("template_version", sa.String(length=60), nullable=False),
        sa.Column("storage_name", sa.String(length=255), nullable=False),
        sa.Column("mime_type", sa.String(length=120), nullable=False, server_default="application/pdf"),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("snapshot_json", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="generated"),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("generated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.UniqueConstraint("offer_reference", name="uq_loan_offer_documents_reference"),
        sa.UniqueConstraint("storage_name", name="uq_loan_offer_documents_storage"),
        sa.UniqueConstraint("offer_id", "offer_version", name="uq_offer_document_version"),
    )
    op.create_index("ix_loan_offer_documents_offer_id", "loan_offer_documents", ["offer_id"])
    op.create_index("ix_loan_offer_documents_application_id", "loan_offer_documents", ["application_id"])
    op.create_index("ix_loan_offer_documents_offer_reference", "loan_offer_documents", ["offer_reference"])
    op.create_index("ix_loan_offer_documents_status", "loan_offer_documents", ["status"])


def downgrade() -> None:
    op.drop_table("loan_offer_documents")
