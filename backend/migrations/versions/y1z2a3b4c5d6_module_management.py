"""Add the database-driven module registry and configuration history."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "y1z2a3b4c5d6"
down_revision: Union[str, Sequence[str], None] = "x0y1z2a3b4c5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # The application historically used SQLAlchemy create_all during startup.
    # On databases created that way, Alembic can still point at the previous
    # revision even though these tables already exist. Mark this migration as
    # applied without destroying or recreating those tables.
    existing_tables = set(sa.inspect(op.get_bind()).get_table_names())
    if {"modules", "module_dependencies", "module_history"}.issubset(existing_tables):
        return
    op.create_table(
        "modules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("module_key", sa.String(length=120), nullable=False),
        sa.Column("module_name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("parent_module_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=60), nullable=False, server_default="operations"),
        sa.Column("icon", sa.String(length=60), nullable=False, server_default="grid"),
        sa.Column("admin_route", sa.String(length=180), nullable=True),
        sa.Column("customer_route", sa.String(length=180), nullable=True),
        sa.Column("supports_admin_portal", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("supports_customer_portal", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("admin_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("customer_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("operational_status", sa.String(length=24), nullable=False, server_default="enabled"),
        sa.Column("implementation_status", sa.String(length=32), nullable=False, server_default="operational"),
        sa.Column("is_protected", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("configuration", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("updated_by_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["parent_module_id"], ["modules.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("module_key", name="uq_modules_module_key"),
    )
    op.create_index("ix_modules_module_key", "modules", ["module_key"], unique=True)
    op.create_index("ix_modules_parent_module_id", "modules", ["parent_module_id"], unique=False)
    op.create_index("ix_modules_category", "modules", ["category"], unique=False)
    op.create_index("ix_modules_operational_status", "modules", ["operational_status"], unique=False)
    op.create_index("ix_modules_implementation_status", "modules", ["implementation_status"], unique=False)
    op.create_index("ix_modules_display_order", "modules", ["display_order"], unique=False)

    op.create_table(
        "module_dependencies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("module_id", sa.Integer(), nullable=False),
        sa.Column("dependency_module_id", sa.Integer(), nullable=False),
        sa.Column("dependency_type", sa.String(length=24), nullable=False, server_default="required"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["module_id"], ["modules.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["dependency_module_id"], ["modules.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("module_id", "dependency_module_id", name="uq_module_dependency"),
    )
    op.create_index("ix_module_dependencies_module_id", "module_dependencies", ["module_id"], unique=False)
    op.create_index("ix_module_dependencies_dependency_module_id", "module_dependencies", ["dependency_module_id"], unique=False)

    op.create_table(
        "module_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("module_id", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column("previous_configuration", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("new_configuration", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["module_id"], ["modules.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_module_history_module_id", "module_history", ["module_id"], unique=False)
    op.create_index("ix_module_history_actor_id", "module_history", ["actor_id"], unique=False)
    op.create_index("ix_module_history_created_at", "module_history", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_module_history_created_at", table_name="module_history")
    op.drop_index("ix_module_history_actor_id", table_name="module_history")
    op.drop_index("ix_module_history_module_id", table_name="module_history")
    op.drop_table("module_history")
    op.drop_index("ix_module_dependencies_dependency_module_id", table_name="module_dependencies")
    op.drop_index("ix_module_dependencies_module_id", table_name="module_dependencies")
    op.drop_table("module_dependencies")
    op.drop_index("ix_modules_display_order", table_name="modules")
    op.drop_index("ix_modules_implementation_status", table_name="modules")
    op.drop_index("ix_modules_operational_status", table_name="modules")
    op.drop_index("ix_modules_category", table_name="modules")
    op.drop_index("ix_modules_parent_module_id", table_name="modules")
    op.drop_index("ix_modules_module_key", table_name="modules")
    op.drop_table("modules")
