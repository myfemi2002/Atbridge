"""Add admin-assisted customer provenance and secure identity capture sessions."""

from alembic import op
import sqlalchemy as sa


revision = "a3b4c5d6e7f8"
down_revision = "z2a3b4c5d6e7"
branch_labels = None
depends_on = None


def _add_column(table: str, column: sa.Column) -> None:
    inspector = sa.inspect(op.get_bind())
    if column.name not in {item["name"] for item in inspector.get_columns(table)}:
        op.add_column(table, column)


def upgrade() -> None:
    _add_column("password_reset_tokens", sa.Column("purpose", sa.String(30), nullable=False, server_default="password_reset"))
    _add_column("customer_profiles", sa.Column("registration_source", sa.String(30), nullable=False, server_default="LEGACY_UNKNOWN"))
    _add_column("customer_profiles", sa.Column("created_by_admin_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    _add_column("customer_profiles", sa.Column("updated_by_admin_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    _add_column("customer_documents", sa.Column("document_side", sa.String(12), nullable=False, server_default="single"))
    _add_column("customer_documents", sa.Column("submission_source", sa.String(30), nullable=False, server_default="LEGACY_UNKNOWN"))
    _add_column("customer_documents", sa.Column("capture_session_id", sa.String(64), nullable=True))
    _add_column("customer_documents", sa.Column("captured_by_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True))
    _add_column("customer_documents", sa.Column("capture_timestamp", sa.DateTime(timezone=True), nullable=True))
    inspector = sa.inspect(op.get_bind())
    if "identity_capture_sessions" not in inspector.get_table_names():
        op.create_table(
            "identity_capture_sessions",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
            sa.Column("actor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("document_type", sa.String(60), nullable=False),
            sa.Column("document_side", sa.String(12), nullable=False, server_default="single"),
            sa.Column("source", sa.String(30), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_identity_capture_sessions_token_hash", "identity_capture_sessions", ["token_hash"], unique=True)
        op.create_index("ix_identity_capture_sessions_customer_id", "identity_capture_sessions", ["customer_id"])


def downgrade() -> None:
    op.drop_table("identity_capture_sessions")
    for table, column in (
        ("customer_documents", "capture_timestamp"),
        ("customer_documents", "captured_by_id"),
        ("customer_documents", "capture_session_id"),
        ("customer_documents", "submission_source"),
        ("customer_documents", "document_side"),
        ("customer_profiles", "updated_by_admin_id"),
        ("customer_profiles", "created_by_admin_id"),
        ("customer_profiles", "registration_source"),
        ("password_reset_tokens", "purpose"),
    ):
        op.drop_column(table, column)
