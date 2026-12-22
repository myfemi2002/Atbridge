"""Add source idempotency constraint for posted financial journals."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "x0y1z2a3b4c5"
down_revision: Union[str, Sequence[str], None] = "w9x0y1z2a3b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_journal_entries_source",
        "journal_entries",
        ["source_type", "source_id"],
        unique=True,
        sqlite_where=sa.text("source_id IS NOT NULL AND source_id != 'None'"),
        postgresql_where=sa.text("source_id IS NOT NULL AND source_id != 'None'"),
    )


def downgrade() -> None:
    op.drop_index("uq_journal_entries_source", table_name="journal_entries")
