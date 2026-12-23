"""Support reusable offer templates, product defaults and selected offer snapshots."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "j5k6l7m8n9o0"
down_revision: Union[str, Sequence[str], None] = "i4j5k6l7m8n9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    tables = set(inspector.get_table_names())

    if "offer_letter_template_products" not in tables:
        op.create_table(
            "offer_letter_template_products",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("offer_letter_templates.id", ondelete="CASCADE"), nullable=False),
            sa.Column("product_id", sa.Integer(), sa.ForeignKey("loan_products.id", ondelete="CASCADE"), nullable=False),
            sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("assigned_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("template_id", "product_id", name="uq_offer_letter_template_product"),
        )
        op.create_index("ix_offer_letter_template_products_template_id", "offer_letter_template_products", ["template_id"])
        op.create_index("ix_offer_letter_template_products_product_id", "offer_letter_template_products", ["product_id"])

    if "loan_offers" in tables:
        existing_columns = {column["name"] for column in inspector.get_columns("loan_offers")}
        with op.batch_alter_table("loan_offers") as batch:
            if "offer_template_id" not in existing_columns:
                batch.add_column(sa.Column("offer_template_id", sa.Integer(), nullable=True))
                batch.create_index("ix_loan_offers_offer_template_id", ["offer_template_id"])
                batch.create_foreign_key("fk_loan_offers_offer_template_id", "offer_letter_templates", ["offer_template_id"], ["id"], ondelete="SET NULL")
            if "offer_template_version" not in existing_columns:
                batch.add_column(sa.Column("offer_template_version", sa.Integer(), nullable=True))

    # Migrate the original one-product assignment into the reusable assignment table.
    if "offer_letter_templates" in tables and "offer_letter_template_products" in set(sa.inspect(bind).get_table_names()):
        bind.execute(sa.text("""
            INSERT INTO offer_letter_template_products (template_id, product_id, is_default, assigned_at)
            SELECT t.id, t.assigned_product_id, :is_default, t.updated_at
            FROM offer_letter_templates t
            WHERE t.assigned_product_id IS NOT NULL
              AND NOT EXISTS (
                SELECT 1 FROM offer_letter_template_products p
                WHERE p.template_id = t.id AND p.product_id = t.assigned_product_id
              )
        """), {"is_default": True})


def downgrade() -> None:
    with op.batch_alter_table("loan_offers") as batch:
        batch.drop_constraint("fk_loan_offers_offer_template_id", type_="foreignkey")
        batch.drop_index("ix_loan_offers_offer_template_id")
        batch.drop_column("offer_template_version")
        batch.drop_column("offer_template_id")
    op.drop_table("offer_letter_template_products")
