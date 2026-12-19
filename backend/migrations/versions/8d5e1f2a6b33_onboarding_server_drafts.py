"""persisted onboarding drafts

Revision ID: 8d5e1f2a6b33
Revises: 7c4d8a1f9b22
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8d5e1f2a6b33"
down_revision: Union[str, Sequence[str], None] = "7c4d8a1f9b22"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("customer_onboarding_progress", sa.Column("draft_json", sa.Text(), nullable=False, server_default="{}"))


def downgrade() -> None:
    op.drop_column("customer_onboarding_progress", "draft_json")
