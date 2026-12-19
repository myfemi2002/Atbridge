"""Add configurable credit assessment policy and immutable assessment records."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "m9n0o1p2q3r4"
down_revision: Union[str, Sequence[str], None] = "l7m8n9o0p1q2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "credit_assessment_categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(60), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("requirements_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("code", name="uq_credit_assessment_category_code"),
    )
    op.create_index("ix_credit_assessment_categories_code", "credit_assessment_categories", ["code"], unique=True)
    op.create_index("ix_credit_assessment_categories_is_active", "credit_assessment_categories", ["is_active"])

    op.create_table(
        "credit_assessment_templates",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("criteria_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("risk_rules_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("published_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_credit_assessment_templates_status", "credit_assessment_templates", ["status"])

    op.create_table(
        "credit_assessment_template_assignments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("template_id", sa.Integer(), sa.ForeignKey("credit_assessment_templates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey("loan_products.id", ondelete="CASCADE"), nullable=True),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("credit_assessment_categories.id", ondelete="CASCADE"), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("template_id", "product_id", "category_id", name="uq_credit_assessment_template_assignment"),
    )
    for name, column in (("template_id", "template_id"), ("product_id", "product_id"), ("category_id", "category_id"), ("is_default", "is_default")):
        op.create_index(f"ix_credit_assessment_template_assignments_{name}", "credit_assessment_template_assignments", [column])

    op.create_table(
        "credit_assessments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(40), nullable=False),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("application_id", sa.Integer(), sa.ForeignKey("loan_applications.id", ondelete="SET NULL"), nullable=True),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey("loan_products.id", ondelete="SET NULL"), nullable=True),
        sa.Column("template_id", sa.Integer(), sa.ForeignKey("credit_assessment_templates.id", ondelete="SET NULL"), nullable=True),
        sa.Column("template_version", sa.Integer(), nullable=True),
        sa.Column("mode", sa.String(24), nullable=False, server_default="general"),
        sa.Column("status", sa.String(32), nullable=False, server_default="completed"),
        sa.Column("customer_category", sa.String(60), nullable=False, server_default="unknown"),
        sa.Column("score", sa.Numeric(6, 2), nullable=True),
        sa.Column("risk_level", sa.String(24), nullable=False, server_default="unassessed"),
        sa.Column("recommendation", sa.String(40), nullable=False, server_default="insufficient_information"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("input_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("result_snapshot_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("triggered_by", sa.String(60), nullable=False, server_default="manual"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("reference", name="uq_credit_assessment_reference"),
    )
    for name, column in (("reference", "reference"), ("customer_id", "customer_id"), ("application_id", "application_id"), ("product_id", "product_id"), ("mode", "mode"), ("status", "status"), ("customer_category", "customer_category"), ("risk_level", "risk_level"), ("recommendation", "recommendation"), ("created_at", "created_at")):
        op.create_index(f"ix_credit_assessments_{name}", "credit_assessments", [column], unique=name == "reference")

    op.create_table(
        "credit_assessment_reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("assessment_id", sa.Integer(), sa.ForeignKey("credit_assessments.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("decision", sa.String(40), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("override", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_credit_assessment_reviews_assessment_id", "credit_assessment_reviews", ["assessment_id"])
    op.create_index("ix_credit_assessment_reviews_reviewer_id", "credit_assessment_reviews", ["reviewer_id"])
    op.create_index("ix_credit_assessment_reviews_created_at", "credit_assessment_reviews", ["created_at"])


def downgrade() -> None:
    op.drop_table("credit_assessment_reviews")
    op.drop_table("credit_assessments")
    op.drop_table("credit_assessment_template_assignments")
    op.drop_table("credit_assessment_templates")
    op.drop_table("credit_assessment_categories")
