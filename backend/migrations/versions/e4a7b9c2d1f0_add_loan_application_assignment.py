"""Add authorized personnel assignment to loan applications."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "e4a7b9c2d1f0"
down_revision: Union[str, Sequence[str], None] = "d7f1a2b3c4e5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    columns = {column["name"] for column in inspector.get_columns("loan_applications")}
    if "assigned_to_id" not in columns:
        op.add_column("loan_applications", sa.Column("assigned_to_id", sa.Integer(), nullable=True))
    if "assigned_by_id" not in columns:
        op.add_column("loan_applications", sa.Column("assigned_by_id", sa.Integer(), nullable=True))
    if "assigned_at" not in columns:
        op.add_column("loan_applications", sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=True))
    if "ix_loan_applications_assigned_to_id" not in {index["name"] for index in inspector.get_indexes("loan_applications")}:
        op.create_index("ix_loan_applications_assigned_to_id", "loan_applications", ["assigned_to_id"])
    foreign_keys = {foreign_key.get("name") for foreign_key in inspector.get_foreign_keys("loan_applications")}
    if bind.dialect.name != "sqlite":
        if "fk_loan_applications_assigned_to_id_users" not in foreign_keys:
            op.create_foreign_key("fk_loan_applications_assigned_to_id_users", "loan_applications", "users", ["assigned_to_id"], ["id"], ondelete="SET NULL")
        if "fk_loan_applications_assigned_by_id_users" not in foreign_keys:
            op.create_foreign_key("fk_loan_applications_assigned_by_id_users", "loan_applications", "users", ["assigned_by_id"], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if bind.dialect.name != "sqlite":
        foreign_keys = {foreign_key.get("name") for foreign_key in inspector.get_foreign_keys("loan_applications")}
        if "fk_loan_applications_assigned_by_id_users" in foreign_keys:
            op.drop_constraint("fk_loan_applications_assigned_by_id_users", "loan_applications", type_="foreignkey")
        if "fk_loan_applications_assigned_to_id_users" in foreign_keys:
            op.drop_constraint("fk_loan_applications_assigned_to_id_users", "loan_applications", type_="foreignkey")
    if "ix_loan_applications_assigned_to_id" in {index["name"] for index in inspector.get_indexes("loan_applications")}:
        op.drop_index("ix_loan_applications_assigned_to_id", table_name="loan_applications")
    columns = {column["name"] for column in inspector.get_columns("loan_applications")}
    for name in ("assigned_at", "assigned_by_id", "assigned_to_id"):
        if name in columns:
            op.drop_column("loan_applications", name)
