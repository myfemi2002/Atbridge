"""Complete property media, schedules, payments, documents and handover."""

from alembic import op
import sqlalchemy as sa

revision = "b1c2d3e4f5a6"
down_revision = "a1b2c3d4e5f6"
branch_labels = None
depends_on = None


def _add(table: str, name: str, column: sa.Column) -> None:
    if name not in {item["name"] for item in sa.inspect(op.get_bind()).get_columns(table)}:
        bind = op.get_bind()
        if bind.dialect.name == "sqlite":
            # SQLite cannot ALTER TABLE ADD COLUMN when the column carries a
            # foreign key. Batch mode is only needed for that dialect.
            with op.batch_alter_table(table, recreate="always") as batch:
                batch.add_column(column)
        else:
            # PostgreSQL can add the column in place. Recreating the table
            # here would try to drop its primary-key index while child tables
            # still reference it through foreign keys.
            op.add_column(table, column)


def upgrade() -> None:
    _add("property_purchases", "reservation_expires_at", sa.Column("reservation_expires_at", sa.DateTime(timezone=True), nullable=True))
    _add("property_purchases", "loan_application_id", sa.Column("loan_application_id", sa.Integer(), sa.ForeignKey("loan_applications.id", name="fk_property_purchases_loan_application_id", ondelete="SET NULL"), nullable=True))
    _add("property_purchases", "documents_issued_at", sa.Column("documents_issued_at", sa.DateTime(timezone=True), nullable=True))
    _add("property_purchases", "handover_completed_at", sa.Column("handover_completed_at", sa.DateTime(timezone=True), nullable=True))
    _add("property_purchases", "finalised_by_id", sa.Column("finalised_by_id", sa.Integer(), sa.ForeignKey("users.id", name="fk_property_purchases_finalised_by_id", ondelete="SET NULL"), nullable=True))
    _add("property_purchases", "finalised_at", sa.Column("finalised_at", sa.DateTime(timezone=True), nullable=True))
    _add("property_purchases", "sale_reference", sa.Column("sale_reference", sa.String(40), nullable=True))
    _add("property_payments", "idempotency_key", sa.Column("idempotency_key", sa.String(120), nullable=True))
    _add("property_payments", "payment_date", sa.Column("payment_date", sa.String(10), nullable=False, server_default=""))
    _add("property_payments", "notes", sa.Column("notes", sa.Text(), nullable=False, server_default=""))
    _add("property_payments", "rejection_reason", sa.Column("rejection_reason", sa.Text(), nullable=True))
    _add("property_payments", "receipt_reference", sa.Column("receipt_reference", sa.String(60), nullable=True))
    _add("property_payments", "reversed_at", sa.Column("reversed_at", sa.DateTime(timezone=True), nullable=True))
    _add("property_payments", "reversal_reason", sa.Column("reversal_reason", sa.Text(), nullable=True))
    _add("property_documents", "status", sa.Column("status", sa.String(24), nullable=False, server_default="draft"))
    _add("property_documents", "approved_by_id", sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id", name="fk_property_documents_approved_by_id", ondelete="SET NULL"), nullable=True))
    _add("property_documents", "approved_at", sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True))

    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "property_media" not in tables:
        op.create_table("property_media", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("property_id", sa.Integer(), sa.ForeignKey("properties.id", ondelete="CASCADE"), nullable=False), sa.Column("media_type", sa.String(24), nullable=False, server_default="image"), sa.Column("category", sa.String(40), nullable=False, server_default="other"), sa.Column("url", sa.String(1000), nullable=False), sa.Column("title", sa.String(180), nullable=False, server_default=""), sa.Column("is_cover", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"), sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_property_media_property_id", "property_media", ["property_id"])
    if "property_instalment_schedules" not in tables:
        op.create_table("property_instalment_schedules", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("purchase_id", sa.Integer(), sa.ForeignKey("property_purchases.id", ondelete="CASCADE"), nullable=False), sa.Column("installment_number", sa.Integer(), nullable=False), sa.Column("due_date", sa.String(10), nullable=False), sa.Column("amount", sa.Numeric(14, 2), nullable=False), sa.Column("status", sa.String(24), nullable=False, server_default="upcoming"), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_property_instalment_schedules_purchase_id", "property_instalment_schedules", ["purchase_id"])
    if "property_handovers" not in tables:
        op.create_table("property_handovers", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("purchase_id", sa.Integer(), sa.ForeignKey("property_purchases.id", ondelete="CASCADE"), nullable=False, unique=True), sa.Column("status", sa.String(24), nullable=False, server_default="pending"), sa.Column("checklist_json", sa.Text(), nullable=False, server_default="{}"), sa.Column("notes", sa.Text(), nullable=False, server_default=""), sa.Column("completed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True), sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_property_handovers_purchase_id", "property_handovers", ["purchase_id"])
    indexes = {item["name"] for table in ("property_purchases", "property_payments") for item in sa.inspect(op.get_bind()).get_indexes(table)}
    for name, table, column in (("uq_property_purchases_sale_reference", "property_purchases", "sale_reference"), ("uq_property_payments_idempotency_key", "property_payments", "idempotency_key"), ("uq_property_payments_receipt_reference", "property_payments", "receipt_reference")):
        if name not in indexes:
            op.create_index(name, table, [column], unique=True)


def downgrade() -> None:
    for table in ("property_handovers", "property_instalment_schedules", "property_media"):
        op.drop_table(table)
