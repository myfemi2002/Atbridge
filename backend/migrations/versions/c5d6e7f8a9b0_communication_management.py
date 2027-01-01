"""Add communication management, preferences, templates and scheduling tables.

This migration is intentionally additive. It does not alter the financial ledger,
loan schedules or repayment records; reminder classification reads those tables
without changing them.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "c5d6e7f8a9b0"
down_revision: Union[str, Sequence[str], None] = "b4c5d6e7f8a9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _index(name: str, table: str, columns: list[str], unique: bool = False) -> None:
    op.create_index(name, table, columns, unique=unique)


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "communication_preferences" not in tables:
        op.create_table(
            "communication_preferences",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("email_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("sms_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("whatsapp_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("in_app_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("whatsapp_number", sa.String(32), nullable=True),
            sa.Column("whatsapp_uses_primary_phone", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("quiet_hours_start", sa.String(5), nullable=True),
            sa.Column("quiet_hours_end", sa.String(5), nullable=True),
            sa.Column("timezone", sa.String(64), nullable=False, server_default="Africa/Lagos"),
            sa.Column("transactional_consent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("user_id", name="uq_communication_preference_user"),
        )
        _index("ix_communication_preferences_user_id", "communication_preferences", ["user_id"], True)

    if "communication_templates" not in tables:
        op.create_table(
            "communication_templates",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("code", sa.String(120), nullable=False),
            sa.Column("name", sa.String(160), nullable=False),
            sa.Column("category", sa.String(40), nullable=False, server_default="transactional"),
            sa.Column("channel", sa.String(24), nullable=False, server_default="email"),
            sa.Column("subject", sa.String(255), nullable=False, server_default=""),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("allowed_variables_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("created_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("code", name="uq_communication_template_code"),
        )
        _index("ix_communication_templates_code", "communication_templates", ["code"], True)
        _index("ix_communication_templates_category", "communication_templates", ["category"])
        _index("ix_communication_templates_status", "communication_templates", ["status"])

    if "communication_template_versions" not in tables:
        op.create_table(
            "communication_template_versions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("template_id", sa.Integer(), sa.ForeignKey("communication_templates.id", ondelete="CASCADE"), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False),
            sa.Column("subject", sa.String(255), nullable=False, server_default=""),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("status", sa.String(24), nullable=False, server_default="draft"),
            sa.Column("changed_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("template_id", "version", name="uq_communication_template_version"),
        )
        _index("ix_communication_template_versions_template_id", "communication_template_versions", ["template_id"])

    if "communication_rules" not in tables:
        op.create_table(
            "communication_rules",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("code", sa.String(120), nullable=False),
            sa.Column("name", sa.String(160), nullable=False),
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
            sa.Column("kind", sa.String(32), nullable=False, server_default="repayment_reminder"),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("days_offset", sa.Integer(), nullable=False, server_default="3"),
            sa.Column("repeat_interval_days", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("send_time", sa.String(5), nullable=False, server_default="08:00"),
            sa.Column("timezone", sa.String(64), nullable=False, server_default="Africa/Lagos"),
            sa.Column("channels_json", sa.Text(), nullable=False, server_default='["in_app","email"]'),
            sa.Column("template_code", sa.String(120), nullable=False, server_default="repayment-reminder"),
            sa.Column("max_per_obligation", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("overdue_aging_days", sa.Integer(), nullable=True),
            sa.Column("live_outbound_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("code", name="uq_communication_rule_code"),
        )
        _index("ix_communication_rules_code", "communication_rules", ["code"], True)
        _index("ix_communication_rules_kind", "communication_rules", ["kind"])
        _index("ix_communication_rules_enabled", "communication_rules", ["enabled"])

    if "communication_scheduled_messages" not in tables:
        op.create_table(
            "communication_scheduled_messages",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("category", sa.String(40), nullable=False, server_default="transactional"),
            sa.Column("template_code", sa.String(120), nullable=True),
            sa.Column("subject", sa.String(255), nullable=False, server_default=""),
            sa.Column("body", sa.Text(), nullable=False, server_default=""),
            sa.Column("variables_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("channels_json", sa.Text(), nullable=False, server_default='["in_app"]'),
            sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("status", sa.String(24), nullable=False, server_default="scheduled"),
            sa.Column("idempotency_key", sa.String(180), nullable=False),
            sa.Column("rule_id", sa.Integer(), sa.ForeignKey("communication_rules.id", ondelete="SET NULL"), nullable=True),
            sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("obligation_key", sa.String(180), nullable=True),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("idempotency_key", name="uq_communication_scheduled_idempotency"),
        )
        _index("ix_communication_scheduled_messages_user_id", "communication_scheduled_messages", ["user_id"])
        _index("ix_communication_scheduled_messages_scheduled_at", "communication_scheduled_messages", ["scheduled_at"])
        _index("ix_communication_scheduled_messages_status", "communication_scheduled_messages", ["status"])
        _index("ix_communication_scheduled_messages_rule_id", "communication_scheduled_messages", ["rule_id"])
        _index("ix_communication_scheduled_messages_obligation_key", "communication_scheduled_messages", ["obligation_key"])

    if "communication_messages" not in tables:
        op.create_table(
            "communication_messages",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("scheduled_message_id", sa.Integer(), sa.ForeignKey("communication_scheduled_messages.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("channel", sa.String(24), nullable=False),
            sa.Column("provider_code", sa.String(40), nullable=True),
            sa.Column("provider_message_id", sa.String(255), nullable=True),
            sa.Column("status", sa.String(24), nullable=False, server_default="queued"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("queued_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        _index("ix_communication_messages_scheduled_message_id", "communication_messages", ["scheduled_message_id"])
        _index("ix_communication_messages_user_id", "communication_messages", ["user_id"])
        _index("ix_communication_messages_channel", "communication_messages", ["channel"])
        _index("ix_communication_messages_status", "communication_messages", ["status"])

    if "communication_rule_runs" not in tables:
        op.create_table(
            "communication_rule_runs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("rule_id", sa.Integer(), sa.ForeignKey("communication_rules.id", ondelete="CASCADE"), nullable=False),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("obligation_key", sa.String(180), nullable=False),
            sa.Column("occurrence_key", sa.String(180), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("rule_id", "user_id", "obligation_key", "occurrence_key", name="uq_communication_rule_run"),
        )
        _index("ix_communication_rule_runs_rule_id", "communication_rule_runs", ["rule_id"])
        _index("ix_communication_rule_runs_user_id", "communication_rule_runs", ["user_id"])


def downgrade() -> None:
    op.drop_table("communication_rule_runs")
    op.drop_table("communication_messages")
    op.drop_table("communication_scheduled_messages")
    op.drop_table("communication_rules")
    op.drop_table("communication_template_versions")
    op.drop_table("communication_templates")
    op.drop_table("communication_preferences")
