"""Align legacy local schemas with the current model constraints."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "i4j5k6l7m8n9"
down_revision: Union[str, Sequence[str], None] = "h3i4j5k6l7m8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _indexes(table: str) -> set[str]:
    return {item["name"] for item in sa.inspect(op.get_bind()).get_indexes(table)}


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)

    if "customer_profiles" in inspector.get_table_names():
        salary_account_param = sa.bindparam("salary_account", type_=sa.Boolean())
        bind.execute(
            sa.text("UPDATE customer_profiles SET salary_account = :salary_account WHERE salary_account IS NULL").bindparams(salary_account_param),
            {"salary_account": False},
        )
        bind.execute(sa.text("UPDATE customer_profiles SET onboarding_status = 'draft' WHERE onboarding_status IS NULL"))
        if bind.dialect.name == "sqlite":
            with op.batch_alter_table("customer_profiles", recreate="always") as batch:
                batch.alter_column("salary_account", existing_type=sa.Boolean(), nullable=False)
                batch.alter_column("onboarding_status", existing_type=sa.String(length=40), nullable=False)
        else:
            op.alter_column("customer_profiles", "salary_account", existing_type=sa.Boolean(), nullable=False)
            op.alter_column("customer_profiles", "onboarding_status", existing_type=sa.String(length=40), nullable=False)
        if "ix_customer_profiles_onboarding_status" not in _indexes("customer_profiles"):
            op.create_index("ix_customer_profiles_onboarding_status", "customer_profiles", ["onboarding_status"])

    if "loan_applications" in inspector.get_table_names():
        if "ix_loan_applications_assigned_to_id" not in _indexes("loan_applications"):
            op.create_index("ix_loan_applications_assigned_to_id", "loan_applications", ["assigned_to_id"])
        existing_fks = {item.get("name") for item in inspector.get_foreign_keys("loan_applications")}
        missing = [
            ("fk_loan_applications_assigned_to_id_users", "assigned_to_id"),
            ("fk_loan_applications_assigned_by_id_users", "assigned_by_id"),
            ("fk_loan_applications_interest_adjustment_requested_by_users", "interest_adjustment_requested_by_id"),
            ("fk_loan_applications_interest_adjustment_approved_by_users", "interest_adjustment_approved_by_id"),
        ]
        if bind.dialect.name == "sqlite":
            missing = [(name, column) for name, column in missing if name not in existing_fks]
            if missing:
                with op.batch_alter_table("loan_applications", recreate="always") as batch:
                    for name, column in missing:
                        batch.create_foreign_key(name, "users", [column], ["id"], ondelete="SET NULL")
        else:
            for name, column in missing:
                if name not in existing_fks:
                    op.create_foreign_key(name, "loan_applications", "users", [column], ["id"], ondelete="SET NULL")


def downgrade() -> None:
    # These are compatibility constraints for legacy schemas; retaining them
    # during downgrade is safer than making existing financial records nullable.
    pass
