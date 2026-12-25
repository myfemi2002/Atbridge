"""Create additive thrift management tables.

This migration deliberately creates only new tables. Existing customer, loan,
collection and accounting records are not changed or rewritten.
"""

from alembic import op
import sqlalchemy as sa


revision = "z2a3b4c5d6e7"
down_revision = "y1z2a3b4c5d6"
branch_labels = None
depends_on = None


def _money():
    return sa.Numeric(14, 2)


def upgrade() -> None:
    # Keep the migration safe for existing development installations where
    # Base.metadata.create_all already materialised the additive tables.
    existing_tables = set(sa.inspect(op.get_bind()).get_table_names())
    thrift_tables = {
        "thrift_packages", "thrift_package_versions", "thrift_rotation_groups",
        "thrift_accounts", "thrift_group_members", "thrift_contribution_schedules",
        "thrift_contributions", "thrift_contribution_allocations",
        "thrift_rotation_schedules", "thrift_payouts", "thrift_default_records",
    }
    if thrift_tables.issubset(existing_tables):
        existing_columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("thrift_packages")}
        if "automatic_group_creation" not in existing_columns:
            op.add_column("thrift_packages", sa.Column("automatic_group_creation", sa.Boolean(), nullable=False, server_default=sa.true()))
        return
    op.create_table(
        "thrift_packages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("thrift_type", sa.String(20), nullable=False),
        sa.Column("default_amount", _money(), nullable=False),
        sa.Column("allow_custom_amount", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("minimum_amount", _money(), nullable=False),
        sa.Column("maximum_amount", _money(), nullable=False),
        sa.Column("frequency", sa.String(20), nullable=False, server_default="monthly"),
        sa.Column("contribution_periods", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("participant_capacity", sa.Integer(), nullable=True),
        sa.Column("automatic_group_creation", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("service_charge_percent", sa.Numeric(8, 4), nullable=False, server_default="0"),
        sa.Column("grace_period_days", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("enrolment_mode", sa.String(24), nullable=False, server_default="automatic"),
        sa.Column("branch", sa.String(120), nullable=True),
        sa.Column("registration_open", sa.String(10), nullable=True),
        sa.Column("registration_close", sa.String(10), nullable=True),
        sa.Column("rotation_start_date", sa.String(10), nullable=True),
        sa.Column("payment_methods_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("eligibility_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("terms", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_thrift_packages_reference", "thrift_packages", ["reference"], unique=True)
    op.create_index("ix_thrift_packages_status", "thrift_packages", ["status"])
    op.create_index("ix_thrift_packages_thrift_type", "thrift_packages", ["thrift_type"])

    op.create_table(
        "thrift_package_versions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("package_id", sa.Integer(), sa.ForeignKey("thrift_packages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("snapshot_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("package_id", "version", name="uq_thrift_package_version"),
    )
    op.create_index("ix_thrift_package_versions_package_id", "thrift_package_versions", ["package_id"])

    op.create_table(
        "thrift_rotation_groups",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(40), nullable=False, unique=True),
        sa.Column("package_id", sa.Integer(), sa.ForeignKey("thrift_packages.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("package_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("branch", sa.String(120), nullable=True),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("contribution_amount", _money(), nullable=False),
        sa.Column("frequency", sa.String(20), nullable=False, server_default="monthly"),
        sa.Column("registration_close", sa.String(10), nullable=True),
        sa.Column("start_date", sa.String(10), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="open_for_enrolment"),
        sa.Column("allocation_status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("allocation_locked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("auto_created", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_thrift_rotation_groups_reference", "thrift_rotation_groups", ["reference"], unique=True)
    op.create_index("ix_thrift_rotation_groups_package_id", "thrift_rotation_groups", ["package_id"])
    op.create_index("ix_thrift_rotation_groups_status", "thrift_rotation_groups", ["status"])

    op.create_table(
        "thrift_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(40), nullable=False, unique=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("package_id", sa.Integer(), sa.ForeignKey("thrift_packages.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("package_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("thrift_rotation_groups.id", ondelete="SET NULL"), nullable=True),
        sa.Column("thrift_type", sa.String(20), nullable=False),
        sa.Column("contribution_amount", _money(), nullable=False),
        sa.Column("frequency", sa.String(20), nullable=False, server_default="monthly"),
        sa.Column("contribution_periods", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("target_amount", _money(), nullable=False),
        sa.Column("start_date", sa.String(10), nullable=False),
        sa.Column("maturity_date", sa.String(10), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="active"),
        sa.Column("terms_accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("collection_agent_id", sa.Integer(), sa.ForeignKey("collection_agent_profiles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_thrift_accounts_reference", "thrift_accounts", ["reference"], unique=True)
    op.create_index("ix_thrift_accounts_customer_id", "thrift_accounts", ["customer_id"])
    op.create_index("ix_thrift_accounts_package_id", "thrift_accounts", ["package_id"])
    op.create_index("ix_thrift_accounts_group_id", "thrift_accounts", ["group_id"])
    op.create_index("ix_thrift_accounts_status", "thrift_accounts", ["status"])

    op.create_table(
        "thrift_group_members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("thrift_rotation_groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("thrift_accounts.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="confirmed"),
        sa.Column("payout_position", sa.Integer(), nullable=True),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("group_id", "customer_id", name="uq_thrift_group_customer"),
        sa.UniqueConstraint("group_id", "payout_position", name="uq_thrift_group_position"),
    )
    op.create_index("ix_thrift_group_members_group_id", "thrift_group_members", ["group_id"])
    op.create_index("ix_thrift_group_members_customer_id", "thrift_group_members", ["customer_id"])

    op.create_table(
        "thrift_contribution_schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("thrift_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("thrift_rotation_groups.id", ondelete="SET NULL"), nullable=True),
        sa.Column("period_number", sa.Integer(), nullable=False),
        sa.Column("rotation_number", sa.Integer(), nullable=True),
        sa.Column("expected_date", sa.String(10), nullable=False),
        sa.Column("expected_amount", _money(), nullable=False),
        sa.Column("verified_amount", _money(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(24), nullable=False, server_default="upcoming"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("account_id", "period_number", name="uq_thrift_schedule_account_period"),
    )
    op.create_index("ix_thrift_contribution_schedules_account_id", "thrift_contribution_schedules", ["account_id"])
    op.create_index("ix_thrift_contribution_schedules_expected_date", "thrift_contribution_schedules", ["expected_date"])

    op.create_table(
        "thrift_contributions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(50), nullable=False, unique=True),
        sa.Column("idempotency_key", sa.String(80), nullable=False, unique=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("thrift_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("thrift_rotation_groups.id", ondelete="SET NULL"), nullable=True),
        sa.Column("amount", _money(), nullable=False),
        sa.Column("payment_date", sa.String(10), nullable=False),
        sa.Column("payment_method", sa.String(30), nullable=False, server_default="cash"),
        sa.Column("transaction_reference", sa.String(120), nullable=True),
        sa.Column("supporting_evidence", sa.Text(), nullable=True),
        sa.Column("collection_agent_id", sa.Integer(), sa.ForeignKey("collection_agent_profiles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("recorded_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("verification_status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("verified_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reversed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_thrift_contribution_positive"),
    )
    op.create_index("ix_thrift_contributions_reference", "thrift_contributions", ["reference"], unique=True)
    op.create_index("ix_thrift_contributions_idempotency_key", "thrift_contributions", ["idempotency_key"], unique=True)
    op.create_index("ix_thrift_contributions_account_id", "thrift_contributions", ["account_id"])
    op.create_index("ix_thrift_contributions_verification_status", "thrift_contributions", ["verification_status"])

    op.create_table(
        "thrift_contribution_allocations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("contribution_id", sa.Integer(), sa.ForeignKey("thrift_contributions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("schedule_id", sa.Integer(), sa.ForeignKey("thrift_contribution_schedules.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("amount", _money(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("contribution_id", "schedule_id", name="uq_thrift_contribution_schedule_allocation"),
    )
    op.create_index("ix_thrift_contribution_allocations_contribution_id", "thrift_contribution_allocations", ["contribution_id"])
    op.create_index("ix_thrift_contribution_allocations_schedule_id", "thrift_contribution_allocations", ["schedule_id"])

    op.create_table(
        "thrift_rotation_schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("thrift_rotation_groups.id", ondelete="CASCADE"), nullable=False),
        sa.Column("rotation_number", sa.Integer(), nullable=False),
        sa.Column("period_start", sa.String(10), nullable=False),
        sa.Column("due_date", sa.String(10), nullable=False),
        sa.Column("payout_date", sa.String(10), nullable=False),
        sa.Column("recipient_member_id", sa.Integer(), sa.ForeignKey("thrift_group_members.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("expected_per_member", _money(), nullable=False),
        sa.Column("expected_gross", _money(), nullable=False),
        sa.Column("verified_group_collection", _money(), nullable=False, server_default="0"),
        sa.Column("outstanding_amount", _money(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(32), nullable=False, server_default="upcoming"),
        sa.Column("payout_status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("group_id", "rotation_number", name="uq_thrift_rotation_number"),
    )
    op.create_index("ix_thrift_rotation_schedules_group_id", "thrift_rotation_schedules", ["group_id"])

    op.create_table(
        "thrift_payouts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("reference", sa.String(50), nullable=False, unique=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("thrift_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("thrift_rotation_groups.id", ondelete="SET NULL"), nullable=True),
        sa.Column("rotation_schedule_id", sa.Integer(), sa.ForeignKey("thrift_rotation_schedules.id", ondelete="SET NULL"), nullable=True, unique=True),
        sa.Column("gross_amount", _money(), nullable=False),
        sa.Column("service_charge", sa.Numeric(14, 2), nullable=False, server_default="0"),
        sa.Column("net_amount", _money(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="pending"),
        sa.Column("approved_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("confirmed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_thrift_payouts_reference", "thrift_payouts", ["reference"], unique=True)
    op.create_index("ix_thrift_payouts_account_id", "thrift_payouts", ["account_id"])
    op.create_index("ix_thrift_payouts_status", "thrift_payouts", ["status"])

    op.create_table(
        "thrift_default_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("thrift_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("schedule_id", sa.Integer(), sa.ForeignKey("thrift_contribution_schedules.id", ondelete="SET NULL"), nullable=True),
        sa.Column("amount", _money(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="open"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_thrift_default_records_account_id", "thrift_default_records", ["account_id"])


def downgrade() -> None:
    for table in (
        "thrift_default_records",
        "thrift_payouts",
        "thrift_rotation_schedules",
        "thrift_contribution_allocations",
        "thrift_contributions",
        "thrift_contribution_schedules",
        "thrift_group_members",
        "thrift_accounts",
        "thrift_rotation_groups",
        "thrift_package_versions",
        "thrift_packages",
    ):
        op.drop_table(table)
