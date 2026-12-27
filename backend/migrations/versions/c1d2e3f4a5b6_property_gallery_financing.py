"""Add managed gallery metadata and existing-loan financing links."""

from alembic import op
import sqlalchemy as sa


revision = "c1d2e3f4a5b6"
down_revision = "b1c2d3e4f5a6"
branch_labels = None
depends_on = None


def _add(table: str, name: str, column: sa.Column) -> None:
    if name not in {item["name"] for item in sa.inspect(op.get_bind()).get_columns(table)}:
        bind = op.get_bind()
        if bind.dialect.name == "sqlite":
            with op.batch_alter_table(table, recreate="always") as batch:
                batch.add_column(column)
        else:
            op.add_column(table, column)


def upgrade() -> None:
    _add("property_media", "caption", sa.Column("caption", sa.String(500), nullable=False, server_default=""))
    _add("property_media", "alt_text", sa.Column("alt_text", sa.String(240), nullable=False, server_default=""))
    _add("property_media", "is_enabled", sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()))
    _add("property_applications", "loan_product_id", sa.Column("loan_product_id", sa.Integer(), sa.ForeignKey("loan_products.id", name="fk_property_applications_loan_product_id", ondelete="SET NULL"), nullable=True))
    _add("property_applications", "loan_application_id", sa.Column("loan_application_id", sa.Integer(), sa.ForeignKey("loan_applications.id", name="fk_property_applications_loan_application_id", ondelete="SET NULL"), nullable=True))

    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "property_financing_options" not in tables:
        op.create_table(
            "property_financing_options",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("property_id", sa.Integer(), sa.ForeignKey("properties.id", ondelete="CASCADE"), nullable=False),
            sa.Column("loan_product_id", sa.Integer(), sa.ForeignKey("loan_products.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("minimum_deposit", sa.Numeric(14, 2), nullable=False, server_default="0"),
            sa.Column("maximum_financing", sa.Numeric(14, 2), nullable=True),
            sa.Column("minimum_term_months", sa.Integer(), nullable=True),
            sa.Column("maximum_term_months", sa.Integer(), nullable=True),
            sa.Column("required_documents_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("property_id", "loan_product_id", name="uq_property_financing_option"),
        )
        op.create_index("ix_property_financing_options_property_id", "property_financing_options", ["property_id"])
        op.create_index("ix_property_financing_options_loan_product_id", "property_financing_options", ["loan_product_id"])
        op.create_index("ix_property_financing_options_active", "property_financing_options", ["active"])

    if "property_funding_allocations" not in tables:
        op.create_table(
            "property_funding_allocations",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("purchase_id", sa.Integer(), sa.ForeignKey("property_purchases.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("loan_id", sa.Integer(), sa.ForeignKey("loans.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("disbursement_id", sa.Integer(), sa.ForeignKey("disbursements.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("amount", sa.Numeric(14, 2), nullable=False),
            sa.Column("status", sa.String(24), nullable=False, server_default="verified"),
            sa.Column("allocated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("disbursement_id", name="uq_property_funding_disbursement"),
        )
        op.create_index("ix_property_funding_allocations_purchase_id", "property_funding_allocations", ["purchase_id"])
        op.create_index("ix_property_funding_allocations_loan_id", "property_funding_allocations", ["loan_id"])
        op.create_index("ix_property_funding_allocations_status", "property_funding_allocations", ["status"])


def downgrade() -> None:
    op.drop_table("property_funding_allocations")
    op.drop_table("property_financing_options")
