"""Unify collection responsibilities with existing staff accounts."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "q3r4s5t6u7v8"
down_revision: Union[str, Sequence[str], None] = "p2q3r4s5t6u7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _index(table: str, name: str, columns: list[str]) -> None:
    inspector = sa.inspect(op.get_bind())
    if name not in {item["name"] for item in inspector.get_indexes(table)}:
        op.create_index(name, table, columns)


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "collection_agent_profiles" not in set(inspector.get_table_names()):
        op.create_table(
            "collection_agent_profiles",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
            sa.Column("agent_reference", sa.String(30), nullable=False, unique=True),
            sa.Column("branch", sa.String(120), nullable=True),
            sa.Column("authorized_branches_json", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("supervisor_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        )
    _index("collection_agent_profiles", "ix_collection_agent_profiles_user_id", ["user_id"])
    _index("collection_agent_profiles", "ix_collection_agent_profiles_agent_reference", ["agent_reference"])
    _index("collection_agent_profiles", "ix_collection_agent_profiles_branch", ["branch"])
    _index("collection_agent_profiles", "ix_collection_agent_profiles_supervisor_id", ["supervisor_id"])
    _index("collection_agent_profiles", "ix_collection_agent_profiles_is_active", ["is_active"])

    permission_rows = [
        ("collections.dashboard.view", "View collection dashboard", "collections"),
        ("collections.customers.view", "View assigned collection customers", "collections"),
        ("collections.loans.view", "View assigned collection loans", "collections"),
        ("collections.record", "Record assigned customer collections", "collections"),
        ("collections.history.view", "View collection history", "collections"),
        ("collections.evidence.upload", "Upload collection evidence", "collections"),
        ("collections.receipts.view", "View collection receipts", "collections"),
        ("collections.receipts.download", "Download collection receipts", "collections"),
        ("collections.performance.view", "View collection performance", "collections"),
        ("collections.agents.view", "View collection agents", "collections"),
        ("collections.agents.create", "Register collection responsibilities", "collections"),
        ("collections.agents.update", "Update collection agent profiles", "collections"),
        ("collections.agents.assign", "Assign customers and loans to agents", "collections"),
        ("collections.agents.deactivate", "Deactivate collection agent profiles", "collections"),
        ("collections.remittances.view", "View collection remittances", "collections"),
        ("collections.remittances.create", "Create collection remittances", "collections"),
        ("collections.remittances.submit", "Submit collection remittances", "collections"),
        ("collections.remittances.verify", "Verify collection remittances", "collections"),
        ("collections.remittances.reject", "Reject collection remittances", "collections"),
        ("collections.remittances.reconcile", "Reconcile collection remittances", "collections"),
        ("collections.reports.view", "View collection reports", "collections"),
        ("collections.reports.export", "Export collection reports", "collections"),
    ]
    bind = op.get_bind()
    for code, name, module in permission_rows:
        exists = bind.execute(sa.text("SELECT id FROM permissions WHERE code = :code"), {"code": code}).scalar()
        if exists is None:
            bind.execute(sa.text("INSERT INTO permissions (code, name, module) VALUES (:code, :name, :module)"), {"code": code, "name": name, "module": module})

    # Keep legacy collection-agent accounts usable, but remove the former
    # broad application/repayment grants from their explicit role rows.
    role_id = bind.execute(sa.text("SELECT id FROM roles WHERE code = 'collection_agent'" )).scalar()
    if role_id is not None:
        bind.execute(sa.text("DELETE FROM role_permissions WHERE role_id = :role_id"), {"role_id": role_id})
        operational_codes = (
            "collections.dashboard.view",
            "collections.customers.view",
            "collections.loans.view",
            "collections.record",
            "collections.history.view",
            "collections.evidence.upload",
            "collections.receipts.view",
            "collections.receipts.download",
            "collections.performance.view",
            "collections.remittances.view",
            "collections.remittances.create",
            "collections.remittances.submit",
        )
        permission_ids = bind.execute(
            sa.text("SELECT id FROM permissions WHERE code IN :codes").bindparams(sa.bindparam("codes", expanding=True)),
            {"codes": operational_codes},
        ).scalars().all()
        for permission_id in permission_ids:
            bind.execute(sa.text("INSERT INTO role_permissions (role_id, permission_id) VALUES (:role_id, :permission_id)"), {"role_id": role_id, "permission_id": permission_id})


def downgrade() -> None:
    bind = op.get_bind()
    role_id = bind.execute(sa.text("SELECT id FROM roles WHERE code = 'collection_agent'" )).scalar()
    if role_id is not None:
        bind.execute(sa.text("DELETE FROM role_permissions WHERE role_id = :role_id AND permission_id IN (SELECT id FROM permissions WHERE code LIKE 'collections.%')"), {"role_id": role_id})
    bind.execute(sa.text("DELETE FROM permissions WHERE code LIKE 'collections.%'"))
    if "collection_agent_profiles" in set(sa.inspect(bind).get_table_names()):
        op.drop_table("collection_agent_profiles")
