"""Add configurable credit assessment policy records and template sections."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "n0o1p2q3r4s5"
down_revision: Union[str, Sequence[str], None] = "m9n0o1p2q3r4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    template_columns = {column["name"] for column in inspector.get_columns("credit_assessment_templates")}
    for name in (
        "assessment_information_json",
        "supporting_documents_json",
        "verification_requirements_json",
        "eligibility_rules_json",
        "precautions_json",
    ):
        if name not in template_columns:
            op.add_column("credit_assessment_templates", sa.Column(name, sa.Text(), nullable=False, server_default="[]"))

    if "credit_assessment_policy_configs" not in inspector.get_table_names():
        op.create_table(
            "credit_assessment_policy_configs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("config_type", sa.String(50), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("published_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        )
    existing_indexes = {index["name"] for index in sa.inspect(op.get_bind()).get_indexes("credit_assessment_policy_configs")}
    if "ix_credit_assessment_policy_configs_config_type" not in existing_indexes:
        op.create_index("ix_credit_assessment_policy_configs_config_type", "credit_assessment_policy_configs", ["config_type"])
    if "ix_credit_assessment_policy_configs_status" not in existing_indexes:
        op.create_index("ix_credit_assessment_policy_configs_status", "credit_assessment_policy_configs", ["status"])


def downgrade() -> None:
    op.drop_index("ix_credit_assessment_policy_configs_status", table_name="credit_assessment_policy_configs")
    op.drop_index("ix_credit_assessment_policy_configs_config_type", table_name="credit_assessment_policy_configs")
    op.drop_table("credit_assessment_policy_configs")
    for name in (
        "precautions_json",
        "eligibility_rules_json",
        "verification_requirements_json",
        "supporting_documents_json",
        "assessment_information_json",
    ):
        op.drop_column("credit_assessment_templates", name)
