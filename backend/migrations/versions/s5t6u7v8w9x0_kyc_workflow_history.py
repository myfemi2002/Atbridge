"""Complete the persistent KYC workflow, history and resubmission model."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "s5t6u7v8w9x0"
down_revision: Union[str, Sequence[str], None] = "r4s5t6u7v8w9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _add_columns(table: str, columns: list[sa.Column]) -> None:
    inspector = sa.inspect(op.get_bind())
    existing = {item["name"] for item in inspector.get_columns(table)}
    with op.batch_alter_table(table) as batch:
        for column in columns:
            if column.name not in existing:
                batch.add_column(column)


def upgrade() -> None:
    _add_columns("customer_profiles", [
        sa.Column("branch", sa.String(120), nullable=True),
    ])
    _add_columns("staff_profiles", [
        sa.Column("branch", sa.String(120), nullable=True),
    ])
    _add_columns("customer_documents", [
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("supersedes_document_id", sa.Integer(), nullable=True),
    ])
    _add_columns("kyc_requirements", [
        sa.Column("applicable_product_ids_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("evidence_requirements_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("validity_days", sa.Integer(), nullable=True),
        sa.Column("reverification_days", sa.Integer(), nullable=True),
        sa.Column("effective_from", sa.String(10), nullable=True),
        sa.Column("effective_to", sa.String(10), nullable=True),
        sa.Column("published_by_id", sa.Integer(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
    ])
    _add_columns("kyc_reviews", [
        sa.Column("branch_snapshot", sa.String(120), nullable=True),
        sa.Column("category_snapshot", sa.String(80), nullable=True),
        sa.Column("requirement_snapshot_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("decision_by_id", sa.Integer(), nullable=True),
        sa.Column("resubmission_count", sa.Integer(), nullable=False, server_default="0"),
    ])
    _add_columns("kyc_review_checks", [
        sa.Column("mandatory", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("verification_method", sa.String(50), nullable=False, server_default="manual_review"),
        sa.Column("requirement_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("evidence_required", sa.Boolean(), nullable=False, server_default=sa.false()),
    ])

    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "kyc_review_history" not in tables:
        op.create_table(
            "kyc_review_history",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("review_id", sa.Integer(), sa.ForeignKey("kyc_reviews.id", ondelete="CASCADE"), nullable=False),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("action", sa.String(60), nullable=False),
            sa.Column("from_status", sa.String(40), nullable=True),
            sa.Column("to_status", sa.String(40), nullable=True),
            sa.Column("reason", sa.Text(), nullable=False, server_default=""),
            sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_kyc_review_history_review_id", "kyc_review_history", ["review_id"])
        op.create_index("ix_kyc_review_history_customer_id", "kyc_review_history", ["customer_id"])
        op.create_index("ix_kyc_review_history_action", "kyc_review_history", ["action"])
        op.create_index("ix_kyc_review_history_created_at", "kyc_review_history", ["created_at"])
    if "kyc_information_requests" not in tables:
        op.create_table(
            "kyc_information_requests",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("review_id", sa.Integer(), sa.ForeignKey("kyc_reviews.id", ondelete="CASCADE"), nullable=False),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("reason", sa.Text(), nullable=False),
            sa.Column("status", sa.String(30), nullable=False, server_default="open"),
            sa.Column("response_note", sa.Text(), nullable=True),
            sa.Column("responded_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_kyc_information_requests_review_id", "kyc_information_requests", ["review_id"])
        op.create_index("ix_kyc_information_requests_customer_id", "kyc_information_requests", ["customer_id"])
        op.create_index("ix_kyc_information_requests_status", "kyc_information_requests", ["status"])
        op.create_index("ix_kyc_information_requests_created_at", "kyc_information_requests", ["created_at"])
    if "kyc_external_verifications" not in tables:
        op.create_table(
            "kyc_external_verifications",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("review_id", sa.Integer(), sa.ForeignKey("kyc_reviews.id", ondelete="CASCADE"), nullable=False),
            sa.Column("check_id", sa.Integer(), sa.ForeignKey("kyc_review_checks.id", ondelete="SET NULL"), nullable=True),
            sa.Column("provider_code", sa.String(80), nullable=False),
            sa.Column("verification_type", sa.String(50), nullable=False),
            sa.Column("status", sa.String(30), nullable=False, server_default="unconfigured"),
            sa.Column("provider_reference", sa.String(160), nullable=True),
            sa.Column("result_summary", sa.Text(), nullable=True),
            sa.Column("failure_reason", sa.Text(), nullable=True),
            sa.Column("requested_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_kyc_external_verifications_customer_id", "kyc_external_verifications", ["customer_id"])
        op.create_index("ix_kyc_external_verifications_review_id", "kyc_external_verifications", ["review_id"])
        op.create_index("ix_kyc_external_verifications_check_id", "kyc_external_verifications", ["check_id"])
        op.create_index("ix_kyc_external_verifications_status", "kyc_external_verifications", ["status"])
    if "kyc_requirement_versions" not in tables:
        op.create_table(
            "kyc_requirement_versions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("requirement_id", sa.Integer(), sa.ForeignKey("kyc_requirements.id", ondelete="CASCADE"), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("snapshot_json", sa.Text(), nullable=False),
            sa.Column("changed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_kyc_requirement_versions_requirement_id", "kyc_requirement_versions", ["requirement_id"])
        op.create_index("ix_kyc_requirement_versions_created_at", "kyc_requirement_versions", ["created_at"])


def downgrade() -> None:
    for table in ("kyc_requirement_versions", "kyc_external_verifications", "kyc_information_requests", "kyc_review_history"):
        op.drop_table(table)
