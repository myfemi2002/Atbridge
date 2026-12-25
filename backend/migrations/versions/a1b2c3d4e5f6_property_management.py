"""Add property catalogue and purchase lifecycle tables."""

from alembic import op
import sqlalchemy as sa

revision = "a1b2c3d4e5f6"
down_revision = "z2a3b4c5d6e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    existing = set(sa.inspect(op.get_bind()).get_table_names())
    money = sa.Numeric(14, 2)
    if "properties" not in existing:
        op.create_table("properties",
            sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(40), nullable=False, unique=True),
            sa.Column("title", sa.String(180), nullable=False), sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("category", sa.String(40), nullable=False, server_default="residential"), sa.Column("status", sa.String(32), nullable=False, server_default="draft"),
            sa.Column("location", sa.String(240), nullable=False, server_default=""), sa.Column("city", sa.String(80), nullable=False, server_default=""), sa.Column("state", sa.String(80), nullable=False, server_default=""),
            sa.Column("price", money, nullable=False), sa.Column("deposit_percent", sa.Numeric(5, 2), nullable=False, server_default="20"), sa.Column("duration_months", sa.Integer(), nullable=False, server_default="12"), sa.Column("image_url", sa.String(1000), nullable=False, server_default=""),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("verified_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("verified_at", sa.DateTime(timezone=True)), sa.Column("published_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_properties_reference", "properties", ["reference"]); op.create_index("ix_properties_status", "properties", ["status"])
    if "property_applications" not in existing:
        op.create_table("property_applications", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(40), nullable=False, unique=True), sa.Column("property_id", sa.Integer(), sa.ForeignKey("properties.id", ondelete="RESTRICT"), nullable=False), sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("purchase_model", sa.String(24), nullable=False, server_default="instalment"), sa.Column("proposed_price", money, nullable=False), sa.Column("initial_deposit", money, nullable=False), sa.Column("status", sa.String(32), nullable=False, server_default="submitted"), sa.Column("notes", sa.Text(), nullable=False, server_default=""), sa.Column("reviewed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("reviewed_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_property_applications_reference", "property_applications", ["reference"]); op.create_index("ix_property_applications_status", "property_applications", ["status"])
    if "property_purchases" not in existing:
        op.create_table("property_purchases", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(40), nullable=False, unique=True), sa.Column("property_id", sa.Integer(), sa.ForeignKey("properties.id", ondelete="RESTRICT"), nullable=False), sa.Column("application_id", sa.Integer(), sa.ForeignKey("property_applications.id", ondelete="SET NULL")), sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("purchase_model", sa.String(24), nullable=False, server_default="instalment"), sa.Column("agreed_price", money, nullable=False), sa.Column("initial_deposit", money, nullable=False), sa.Column("status", sa.String(32), nullable=False, server_default="reserved"), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_property_purchases_reference", "property_purchases", ["reference"]); op.create_index("ix_property_purchases_status", "property_purchases", ["status"])
    if "property_payments" not in existing:
        op.create_table("property_payments", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("reference", sa.String(40), nullable=False, unique=True), sa.Column("purchase_id", sa.Integer(), sa.ForeignKey("property_purchases.id", ondelete="RESTRICT"), nullable=False), sa.Column("amount", money, nullable=False), sa.Column("payment_method", sa.String(24), nullable=False, server_default="transfer"), sa.Column("transaction_reference", sa.String(120), unique=True), sa.Column("evidence_url", sa.String(1000), nullable=False, server_default=""), sa.Column("status", sa.String(24), nullable=False, server_default="pending"), sa.Column("recorded_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("verified_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL")), sa.Column("verified_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_property_payments_reference", "property_payments", ["reference"]); op.create_index("ix_property_payments_status", "property_payments", ["status"])
    if "property_documents" not in existing:
        op.create_table("property_documents", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("purchase_id", sa.Integer(), sa.ForeignKey("property_purchases.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(180), nullable=False), sa.Column("document_type", sa.String(40), nullable=False, server_default="agreement"), sa.Column("url", sa.String(1000), nullable=False, server_default=""), sa.Column("customer_visible", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("issued_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))


def downgrade() -> None:
    for table in ("property_documents", "property_payments", "property_purchases", "property_applications", "properties"):
        op.drop_table(table)
