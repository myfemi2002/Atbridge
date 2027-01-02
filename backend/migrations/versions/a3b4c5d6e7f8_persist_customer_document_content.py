"""Persist customer document bytes for reliable production previews."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# This file historically shared a revision id with the admin-assisted capture
# migration. Keep the migration itself intact but give it a unique identity so
# Alembic can build a deterministic graph on existing deployments.
revision: str = "a3b4c5d6e7f9"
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
