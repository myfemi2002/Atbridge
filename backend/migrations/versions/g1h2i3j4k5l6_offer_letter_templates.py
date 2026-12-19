"""Add editable offer-letter templates and immutable template versions."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "g1h2i3j4k5l6"
down_revision: Union[str, Sequence[str], None] = "f2b6c8d9e0a1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "offer_letter_templates" not in tables:
        op.create_table(
            "offer_letter_templates",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(length=160), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("assigned_product_id", sa.Integer(), sa.ForeignKey("loan_products.id", ondelete="SET NULL"), nullable=True),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="draft"),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_offer_letter_templates_assigned_product_id", "offer_letter_templates", ["assigned_product_id"])
        op.create_index("ix_offer_letter_templates_status", "offer_letter_templates", ["status"])
    if "offer_letter_template_versions" not in tables:
        op.create_table(
            "offer_letter_template_versions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("offer_letter_templates.id", ondelete="CASCADE"), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("content_html", sa.Text(), nullable=False),
            sa.Column("content_text", sa.Text(), nullable=False),
            sa.Column("content_hash", sa.String(length=64), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False, server_default="draft"),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
            sa.UniqueConstraint("template_id", "version", name="uq_offer_letter_template_version"),
        )
        op.create_index("ix_offer_letter_template_versions_template_id", "offer_letter_template_versions", ["template_id"])
        op.create_index("ix_offer_letter_template_versions_status", "offer_letter_template_versions", ["status"])


def downgrade() -> None:
    op.drop_table("offer_letter_template_versions")
    op.drop_table("offer_letter_templates")
