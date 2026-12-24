"""Add day-based product terms and application interest adjustment fields."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4e8b0a1d6f2"
down_revision: Union[str, Sequence[str], None] = ("b7c1f3a9d2e4", "3b3795a91aac")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    columns = {
        "loan_products": (
            sa.Column("term_days", sa.Integer(), nullable=True),
            sa.Column("min_term_days", sa.Integer(), nullable=True),
            sa.Column("max_term_days", sa.Integer(), nullable=True),
        ),
        "loan_applications": (
            sa.Column("term_days", sa.Integer(), nullable=True),
            sa.Column("default_interest_rate", sa.Numeric(8, 4), nullable=True),
            sa.Column("proposed_interest_rate", sa.Numeric(8, 4), nullable=True),
            sa.Column("approved_interest_rate", sa.Numeric(8, 4), nullable=True),
            sa.Column("interest_adjustment_reason", sa.Text(), nullable=True),
            sa.Column("interest_adjustment_requested_by_id", sa.Integer(), sa.ForeignKey("users.id", name="fk_loan_applications_interest_adjustment_requested_by_users", ondelete="SET NULL"), nullable=True),
            sa.Column("interest_adjustment_approved_by_id", sa.Integer(), sa.ForeignKey("users.id", name="fk_loan_applications_interest_adjustment_approved_by_users", ondelete="SET NULL"), nullable=True),
            sa.Column("interest_adjustment_requested_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("interest_adjustment_approved_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("terms_version", sa.Integer(), nullable=False, server_default="1"),
        ),
        "loans": (sa.Column("term_days", sa.Integer(), nullable=True),),
    }
    if bind.dialect.name == "sqlite":
        # SQLite cannot add a column containing a foreign-key constraint with
        # ALTER TABLE. Alembic's batch operation rebuilds only the affected
        # table, preserving all existing rows and constraints.
        for table_name, table_columns in columns.items():
            with op.batch_alter_table(table_name, recreate="always") as batch:
                for column in table_columns:
                    batch.add_column(column)
    else:
        for table_name, table_columns in columns.items():
            for column in table_columns:
                op.add_column(table_name, column)


def downgrade() -> None:
    bind = op.get_bind()
    columns = {
        "loans": ("term_days",),
        "loan_applications": (
            "terms_version",
            "interest_adjustment_approved_at",
            "interest_adjustment_requested_at",
            "interest_adjustment_approved_by_id",
            "interest_adjustment_requested_by_id",
            "interest_adjustment_reason",
            "approved_interest_rate",
            "proposed_interest_rate",
            "default_interest_rate",
            "term_days",
        ),
        "loan_products": ("max_term_days", "min_term_days", "term_days"),
    }
    if bind.dialect.name == "sqlite":
        for table_name, column_names in columns.items():
            with op.batch_alter_table(table_name, recreate="always") as batch:
                for column_name in column_names:
                    batch.drop_column(column_name)
    else:
        for table_name, column_names in columns.items():
            for column_name in column_names:
                op.drop_column(table_name, column_name)
