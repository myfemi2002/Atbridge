"""Prevent concurrent reservations of the same property."""

from alembic import op
import sqlalchemy as sa


revision = "d1e2f3a4b5c6"
down_revision = "c1d2e3f4a5b6"
branch_labels = None
depends_on = None


INDEX_NAME = "uq_property_purchases_active_property"
ACTIVE_STATUSES = "status IN ('reserved', 'payment_in_progress', 'fully_paid')"


def upgrade() -> None:
    existing = {item["name"] for item in sa.inspect(op.get_bind()).get_indexes("property_purchases")}
    if INDEX_NAME not in existing:
        op.create_index(
            INDEX_NAME,
            "property_purchases",
            ["property_id"],
            unique=True,
            postgresql_where=sa.text(ACTIVE_STATUSES),
            sqlite_where=sa.text(ACTIVE_STATUSES),
        )


def downgrade() -> None:
    op.drop_index(INDEX_NAME, table_name="property_purchases")
