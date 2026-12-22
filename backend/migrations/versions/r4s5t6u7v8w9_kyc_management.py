"""Add database-backed KYC reviews, checks and document review metadata."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "r4s5t6u7v8w9"
down_revision: Union[str, Sequence[str], None] = "q3r4s5t6u7v8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "kyc_requirements" not in tables:
        op.create_table(
            "kyc_requirements",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("code", sa.String(80), nullable=False),
            sa.Column("name", sa.String(160), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category_code", sa.String(80), nullable=False, server_default="all"),
            sa.Column("requirement_type", sa.String(40), nullable=False, server_default="information"),
            sa.Column("mandatory", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("accepted_document_types_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("verification_method", sa.String(50), nullable=False, server_default="manual_review"),
            sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("code", name="uq_kyc_requirement_code"),
        )
        op.create_index("ix_kyc_requirements_code", "kyc_requirements", ["code"], unique=True)
        op.create_index("ix_kyc_requirements_category_code", "kyc_requirements", ["category_code"])
        op.create_index("ix_kyc_requirements_status", "kyc_requirements", ["status"])

    if "kyc_reviews" not in tables:
        op.create_table(
            "kyc_reviews",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("status", sa.String(40), nullable=False, server_default="pending"),
            sa.Column("assigned_reviewer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("requested_information", sa.Text(), nullable=True),
            sa.Column("decision_reason", sa.Text(), nullable=True),
            sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("customer_id", name="uq_kyc_review_customer"),
        )
        op.create_index("ix_kyc_reviews_customer_id", "kyc_reviews", ["customer_id"], unique=True)
        op.create_index("ix_kyc_reviews_status", "kyc_reviews", ["status"])
        op.create_index("ix_kyc_reviews_assigned_reviewer_id", "kyc_reviews", ["assigned_reviewer_id"])

    if "kyc_review_checks" not in tables:
        op.create_table(
            "kyc_review_checks",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("review_id", sa.Integer(), sa.ForeignKey("kyc_reviews.id", ondelete="CASCADE"), nullable=False),
            sa.Column("requirement_code", sa.String(80), nullable=False),
            sa.Column("label", sa.String(160), nullable=False),
            sa.Column("status", sa.String(40), nullable=False, server_default="pending"),
            sa.Column("evidence_note", sa.Text(), nullable=True),
            sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_kyc_review_checks_review_id", "kyc_review_checks", ["review_id"])
        op.create_index("ix_kyc_review_checks_requirement_code", "kyc_review_checks", ["requirement_code"])
        op.create_index("ix_kyc_review_checks_status", "kyc_review_checks", ["status"])

    document_columns = {column["name"] for column in inspector.get_columns("customer_documents")}
    with op.batch_alter_table("customer_documents") as batch:
        if "reviewed_by_id" not in document_columns:
            batch.add_column(sa.Column("reviewed_by_id", sa.Integer(), nullable=True))
        if "reviewed_at" not in document_columns:
            batch.add_column(sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True))
        if "review_comment" not in document_columns:
            batch.add_column(sa.Column("review_comment", sa.Text(), nullable=True))
        if "expires_at" not in document_columns:
            batch.add_column(sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_table("kyc_review_checks")
    op.drop_table("kyc_reviews")
    op.drop_table("kyc_requirements")
