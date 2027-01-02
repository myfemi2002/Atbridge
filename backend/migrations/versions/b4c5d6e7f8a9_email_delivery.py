"""Add transactional email provider configuration and outbox tables."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "b4c5d6e7f8a9"
down_revision: Union[str, Sequence[str], None] = ("a3b4c5d6e7f8", "a3b4c5d6e7f9", "d1e2f3a4b5c6")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Development installs historically call Base.metadata.create_all before
    # Alembic runs. If that already materialised the complete additive email
    # schema, mark this revision as applied instead of attempting to recreate
    # tables and failing with "already exists". Fresh databases still follow
    # the normal migration path below.
    existing_tables = set(sa.inspect(op.get_bind()).get_table_names())
    email_tables = {"email_provider_configs", "email_deliveries", "email_suppressions", "email_webhook_events"}
    if email_tables.issubset(existing_tables):
        return
    op.create_table("email_provider_configs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider_code", sa.String(length=40), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_primary", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="unconfigured"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("provider_code", name="uq_email_provider_code"),
    )
    op.create_index("ix_email_provider_configs_provider_code", "email_provider_configs", ["provider_code"], unique=True)
    op.create_index("ix_email_provider_configs_enabled", "email_provider_configs", ["enabled"])
    op.create_table("email_deliveries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("event_key", sa.String(length=180), nullable=False),
        sa.Column("recipient_email", sa.String(length=320), nullable=False),
        sa.Column("recipient_name", sa.String(length=160), nullable=True),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("html_body", sa.Text(), nullable=False),
        sa.Column("text_body", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=30), nullable=False, server_default="transactional"),
        sa.Column("idempotency_key", sa.String(length=180), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="queued"),
        sa.Column("provider_code", sa.String(length=40), nullable=True),
        sa.Column("provider_message_id", sa.String(length=255), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("queued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("bounced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("complained_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("idempotency_key", name="uq_email_delivery_idempotency"),
    )
    for index, column in (("recipient_email", "recipient_email"), ("event_key", "event_key"), ("status", "status"), ("provider_message_id", "provider_message_id"), ("created_at", "created_at")):
        op.create_index(f"ix_email_deliveries_{index}", "email_deliveries", [column])
    op.create_index("ix_email_deliveries_idempotency_key", "email_deliveries", ["idempotency_key"], unique=True)
    op.create_table("email_suppressions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("reason", sa.String(length=40), nullable=False, server_default="complaint"),
        sa.Column("source", sa.String(length=40), nullable=False, server_default="provider_webhook"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("email", name="uq_email_suppression_email"),
    )
    op.create_index("ix_email_suppressions_email", "email_suppressions", ["email"], unique=True)
    op.create_table("email_webhook_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider_code", sa.String(length=40), nullable=False),
        sa.Column("external_event_id", sa.String(length=255), nullable=False),
        sa.Column("event_type", sa.String(length=80), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("external_event_id", name="uq_email_webhook_external_id"),
    )
    op.create_index("ix_email_webhook_events_provider_code", "email_webhook_events", ["provider_code"])
    op.create_index("ix_email_webhook_events_external_event_id", "email_webhook_events", ["external_event_id"], unique=True)


def downgrade() -> None:
    op.drop_table("email_webhook_events")
    op.drop_table("email_suppressions")
    op.drop_table("email_deliveries")
    op.drop_table("email_provider_configs")
