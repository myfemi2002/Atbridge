"""Persist customer document bytes for reliable production previews."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "a3b4c5d6e7f8"
down_revision: Union[str, Sequence[str], None] = "z2a3b4c5d6e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("customer_documents")}
    if "content" not in columns:
        with op.batch_alter_table("customer_documents") as batch:
            batch.add_column(sa.Column("content", sa.LargeBinary(), nullable=True))


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    columns = {column["name"] for column in inspector.get_columns("customer_documents")}
    if "content" in columns:
        with op.batch_alter_table("customer_documents") as batch:
            batch.drop_column("content")
