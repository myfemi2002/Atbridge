"""Add day-based product terms and application interest adjustment fields."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4e8b0a1d6f2"
down_revision: Union[str, Sequence[str], None] = ("b7c1f3a9d2e4", "3b3795a91aac")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("loan_products", sa.Column("term_days", sa.Integer(), nullable=True))
    op.add_column("loan_products", sa.Column("min_term_days", sa.Integer(), nullable=True))
    op.add_column("loan_products", sa.Column("max_term_days", sa.Integer(), nullable=True))
    op.add_column("loan_applications", sa.Column("term_days", sa.Integer(), nullable=True))
    op.add_column("loan_applications", sa.Column("default_interest_rate", sa.Numeric(8, 4), nullable=True))
    op.add_column("loan_applications", sa.Column("proposed_interest_rate", sa.Numeric(8, 4), nullable=True))
    op.add_column("loan_applications", sa.Column("approved_interest_rate", sa.Numeric(8, 4), nullable=True))
    op.add_column("loan_applications", sa.Column("interest_adjustment_reason", sa.Text(), nullable=True))
    op.add_column("loan_applications", sa.Column("interest_adjustment_requested_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    op.add_column("loan_applications", sa.Column("interest_adjustment_approved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    op.add_column("loan_applications", sa.Column("interest_adjustment_requested_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("loan_applications", sa.Column("interest_adjustment_approved_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("loan_applications", sa.Column("terms_version", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("loans", sa.Column("term_days", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("loans", "term_days")
    op.drop_column("loan_applications", "terms_version")
    op.drop_column("loan_applications", "interest_adjustment_approved_at")
    op.drop_column("loan_applications", "interest_adjustment_requested_at")
    op.drop_column("loan_applications", "interest_adjustment_approved_by_id")
    op.drop_column("loan_applications", "interest_adjustment_requested_by_id")
    op.drop_column("loan_applications", "interest_adjustment_reason")
    op.drop_column("loan_applications", "approved_interest_rate")
    op.drop_column("loan_applications", "proposed_interest_rate")
    op.drop_column("loan_applications", "default_interest_rate")
    op.drop_column("loan_applications", "term_days")
    op.drop_column("loan_products", "max_term_days")
    op.drop_column("loan_products", "min_term_days")
    op.drop_column("loan_products", "term_days")
