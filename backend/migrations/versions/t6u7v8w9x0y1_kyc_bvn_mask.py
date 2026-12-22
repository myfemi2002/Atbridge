"""Persist the masked BVN suffix separately from encrypted identity data."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "t6u7v8w9x0y1"
down_revision: Union[str, Sequence[str], None] = "s5t6u7v8w9x0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {item["name"] for item in inspector.get_columns("customer_profiles")}
    if "bvn_last4" not in columns:
        with op.batch_alter_table("customer_profiles") as batch:
            batch.add_column(sa.Column("bvn_last4", sa.String(4), nullable=True))


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {item["name"] for item in inspector.get_columns("customer_profiles")}
    if "bvn_last4" in columns:
        with op.batch_alter_table("customer_profiles") as batch:
            batch.drop_column("bvn_last4")
