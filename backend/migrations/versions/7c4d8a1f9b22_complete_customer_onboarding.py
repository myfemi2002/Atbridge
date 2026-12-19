"""complete customer onboarding workflow

Revision ID: 7c4d8a1f9b22
Revises: 3aea25ed4ba0
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "7c4d8a1f9b22"
down_revision: Union[str, Sequence[str], None] = "3aea25ed4ba0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    profile_columns = [
        ("customer_reference", sa.String(24)), ("city", sa.String(100)), ("nationality", sa.String(80)),
        ("profile_photo_document_id", sa.Integer()), ("nin_encrypted", sa.Text()), ("nin_lookup_hash", sa.String(64)),
        ("bvn_encrypted", sa.Text()), ("bvn_lookup_hash", sa.String(64)), ("identity_type", sa.String(50)),
        ("identity_number_encrypted", sa.Text()), ("identity_expiry_date", sa.String(10)),
        ("state_of_employment", sa.String(80)), ("local_government_of_employment", sa.String(100)),
        ("employer_contact", sa.String(160)), ("business_name", sa.String(160)), ("business_address", sa.Text()),
        ("business_duration_years", sa.Integer()), ("bank_account_encrypted", sa.Text()),
        ("other_income", sa.Numeric(14, 2)), ("salary_account", sa.Boolean(),),
        ("onboarding_status", sa.String(40)), ("terms_version", sa.String(40)), ("privacy_version", sa.String(40)),
        ("terms_accepted_at", sa.DateTime(timezone=True)), ("privacy_accepted_at", sa.DateTime(timezone=True)),
    ]
    for name, column_type in profile_columns:
        op.add_column("customer_profiles", sa.Column(name, column_type, nullable=True))
    op.create_index("ix_customer_profiles_customer_reference", "customer_profiles", ["customer_reference"], unique=True)
    op.create_index("ix_customer_profiles_nin_lookup_hash", "customer_profiles", ["nin_lookup_hash"], unique=False)
    op.create_index("ix_customer_profiles_bvn_lookup_hash", "customer_profiles", ["bvn_lookup_hash"], unique=False)

    op.create_table(
        "customer_onboarding_progress",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("current_step", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("completion_percent", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(40), nullable=False, server_default="draft"),
        sa.Column("correction_note", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_customer_onboarding_progress_customer_id", "customer_onboarding_progress", ["customer_id"], unique=True)
    op.create_index("ix_customer_onboarding_progress_status", "customer_onboarding_progress", ["status"], unique=False)

    op.create_table(
        "customer_consents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("consent_type", sa.String(60), nullable=False),
        sa.Column("version", sa.String(40), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("customer_id", "consent_type", "version", name="uq_customer_consent_version"),
    )
    op.create_index("ix_customer_consents_customer_id", "customer_consents", ["customer_id"], unique=False)

    op.create_table(
        "customer_onboarding_submissions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, unique=True),
        sa.Column("reference", sa.String(40), nullable=False, unique=True),
        sa.Column("status", sa.String(40), nullable=False, server_default="submitted"),
        sa.Column("declarations_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_customer_onboarding_submissions_customer_id", "customer_onboarding_submissions", ["customer_id"], unique=True)
    op.create_index("ix_customer_onboarding_submissions_reference", "customer_onboarding_submissions", ["reference"], unique=True)
    op.create_index("ix_customer_onboarding_submissions_status", "customer_onboarding_submissions", ["status"], unique=False)

    op.create_table(
        "customer_next_of_kin",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("full_name", sa.String(160), nullable=False), sa.Column("relationship", sa.String(80), nullable=False),
        sa.Column("phone", sa.String(32), nullable=False), sa.Column("alternative_phone", sa.String(32)),
        sa.Column("email", sa.String(320)), sa.Column("address", sa.Text(), nullable=False), sa.Column("occupation", sa.String(120)),
    )
    op.create_index("ix_customer_next_of_kin_customer_id", "customer_next_of_kin", ["customer_id"], unique=True)

    op.create_table(
        "customer_guarantors",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("full_name", sa.String(160), nullable=False), sa.Column("relationship", sa.String(80), nullable=False),
        sa.Column("phone", sa.String(32), nullable=False), sa.Column("email", sa.String(320)), sa.Column("address", sa.Text(), nullable=False),
        sa.Column("occupation", sa.String(120)), sa.Column("employer_or_business", sa.String(160)),
        sa.Column("consent_accepted", sa.Boolean(), nullable=False, server_default=sa.false()), sa.Column("verification_status", sa.String(30), nullable=False, server_default="pending"),
    )
    op.create_index("ix_customer_guarantors_customer_id", "customer_guarantors", ["customer_id"], unique=False)

    op.create_table(
        "reference_states",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("code", sa.String(10), nullable=False, unique=True), sa.Column("name", sa.String(80), nullable=False, unique=True),
    )
    op.create_table(
        "reference_local_governments",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("state_id", sa.Integer(), sa.ForeignKey("reference_states.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(100), nullable=False),
        sa.UniqueConstraint("state_id", "name", name="uq_reference_lga_state_name"),
    )
    op.create_index("ix_reference_states_code", "reference_states", ["code"], unique=True)
    op.create_index("ix_reference_local_governments_state_id", "reference_local_governments", ["state_id"], unique=False)
    op.create_table(
        "employment_categories",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("code", sa.String(50), nullable=False, unique=True), sa.Column("name", sa.String(100), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "reference_banks",
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("code", sa.String(20), nullable=False, unique=True), sa.Column("name", sa.String(120), nullable=False, unique=True), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
    )


def downgrade() -> None:
    op.drop_table("reference_banks")
    op.drop_table("employment_categories")
    op.drop_index("ix_reference_local_governments_state_id", table_name="reference_local_governments")
    op.drop_index("ix_reference_states_code", table_name="reference_states")
    op.drop_table("reference_local_governments")
    op.drop_table("reference_states")
    op.drop_index("ix_customer_guarantors_customer_id", table_name="customer_guarantors")
    op.drop_table("customer_guarantors")
    op.drop_index("ix_customer_next_of_kin_customer_id", table_name="customer_next_of_kin")
    op.drop_table("customer_next_of_kin")
    op.drop_index("ix_customer_onboarding_submissions_status", table_name="customer_onboarding_submissions")
    op.drop_index("ix_customer_onboarding_submissions_reference", table_name="customer_onboarding_submissions")
    op.drop_index("ix_customer_onboarding_submissions_customer_id", table_name="customer_onboarding_submissions")
    op.drop_table("customer_onboarding_submissions")
    op.drop_index("ix_customer_consents_customer_id", table_name="customer_consents")
    op.drop_table("customer_consents")
    op.drop_index("ix_customer_onboarding_progress_status", table_name="customer_onboarding_progress")
    op.drop_index("ix_customer_onboarding_progress_customer_id", table_name="customer_onboarding_progress")
    op.drop_table("customer_onboarding_progress")
    for name in ["privacy_accepted_at", "terms_accepted_at", "privacy_version", "terms_version", "onboarding_status", "salary_account", "other_income", "bank_account_encrypted", "business_duration_years", "business_address", "business_name", "employer_contact", "local_government_of_employment", "state_of_employment", "identity_expiry_date", "identity_number_encrypted", "identity_type", "bvn_lookup_hash", "bvn_encrypted", "nin_lookup_hash", "nin_encrypted", "profile_photo_document_id", "nationality", "city", "customer_reference"]:
        op.drop_column("customer_profiles", name)
