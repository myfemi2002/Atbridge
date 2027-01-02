"""Add durable communication automation state and approved special days."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "d6e7f8a9b0c1"
down_revision: Union[str, Sequence[str], None] = "c5d6e7f8a9b0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "communication_automation_state" not in tables:
        op.create_table(
            "communication_automation_state",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("automation_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("emergency_paused", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("timezone", sa.String(64), nullable=False, server_default="Africa/Lagos"),
            sa.Column("worker_id", sa.String(120), nullable=True),
            sa.Column("lease_until", sa.DateTime(timezone=True), nullable=True),
            sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_heartbeat_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_successful_evaluation_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_job_processed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("next_evaluation_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_communication_automation_state_lease_until", "communication_automation_state", ["lease_until"])
        op.create_index("ix_communication_automation_state_last_heartbeat_at", "communication_automation_state", ["last_heartbeat_at"])

    if "communication_special_days" not in tables:
        op.create_table(
            "communication_special_days",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("code", sa.String(120), nullable=False),
            sa.Column("name", sa.String(160), nullable=False),
            sa.Column("occasion_date", sa.String(10), nullable=False),
            sa.Column("send_time", sa.String(5), nullable=False, server_default="08:00"),
            sa.Column("timezone", sa.String(64), nullable=False, server_default="Africa/Lagos"),
            sa.Column("template_code", sa.String(120), nullable=False),
            sa.Column("channels_json", sa.Text(), nullable=False, server_default='["in_app","email"]'),
            sa.Column("recurrence", sa.String(16), nullable=False, server_default="annual"),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("code", name="uq_communication_special_day_code"),
        )
        op.create_index("ix_communication_special_days_code", "communication_special_days", ["code"], unique=True)
        op.create_index("ix_communication_special_days_occasion_date", "communication_special_days", ["occasion_date"])
        op.create_index("ix_communication_special_days_enabled", "communication_special_days", ["enabled"])

    # The original communication seed created the two safe in-app repayment
    # rules disabled. Activate only untouched seed rows; an administrator's
    # explicit decision is preserved because the API records updated_by_id.
    if "communication_rules" in tables:
        op.execute(sa.text("UPDATE communication_rules SET enabled = TRUE WHERE code IN ('repayment-due-soon', 'repayment-overdue-daily') AND enabled = FALSE AND updated_by_id IS NULL"))


def downgrade() -> None:
    op.drop_table("communication_special_days")
    op.drop_table("communication_automation_state")
