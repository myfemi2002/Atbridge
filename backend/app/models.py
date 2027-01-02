from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, JSON, LargeBinary, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    role: Mapped[str] = mapped_column(String(40), default="customer", index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    profile: Mapped["CustomerProfile | None"] = relationship(back_populates="user", uselist=False, foreign_keys="CustomerProfile.user_id")


class SessionRecord(Base):
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    csrf_token: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    purpose: Mapped[str] = mapped_column(String(30), default="password_reset", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CustomerProfile(Base):
    __tablename__ = "customer_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    customer_reference: Mapped[str | None] = mapped_column(String(24), unique=True, index=True, nullable=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    other_names: Mapped[str | None] = mapped_column(String(120), nullable=True)
    date_of_birth: Mapped[str | None] = mapped_column(String(10), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    local_government: Mapped[str | None] = mapped_column(String(100), nullable=True)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    nationality: Mapped[str | None] = mapped_column(String(80), nullable=True)
    profile_photo_document_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    nin_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    nin_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    nin_lookup_hash: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    bvn_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    bvn_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    bvn_lookup_hash: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    identity_type: Mapped[str | None] = mapped_column(String(50), nullable=True)
    identity_number_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    identity_expiry_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    gender: Mapped[str | None] = mapped_column(String(40), nullable=True)
    marital_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    employment_category: Mapped[str | None] = mapped_column(String(80), nullable=True)
    employer: Mapped[str | None] = mapped_column(String(160), nullable=True)
    state_of_employment: Mapped[str | None] = mapped_column(String(80), nullable=True)
    local_government_of_employment: Mapped[str | None] = mapped_column(String(100), nullable=True)
    department: Mapped[str | None] = mapped_column(String(120), nullable=True)
    staff_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    payroll_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    job_designation: Mapped[str | None] = mapped_column(String(120), nullable=True)
    salary_grade_level: Mapped[str | None] = mapped_column(String(40), nullable=True)
    employment_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    employment_status: Mapped[str | None] = mapped_column(String(60), nullable=True)
    employer_contact: Mapped[str | None] = mapped_column(String(160), nullable=True)
    business_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    business_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    business_duration_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gross_monthly_salary: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    net_monthly_salary: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    existing_loan_deductions: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    financial_commitments: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    bank_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    bank_account_last4: Mapped[str | None] = mapped_column(String(4), nullable=True)
    bank_account_holder_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    bank_account_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    other_income: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    salary_account: Mapped[bool] = mapped_column(Boolean, default=False)
    next_of_kin_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    next_of_kin_relationship: Mapped[str | None] = mapped_column(String(80), nullable=True)
    next_of_kin_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    guarantor_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    guarantor_relationship: Mapped[str | None] = mapped_column(String(80), nullable=True)
    guarantor_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    kyc_status: Mapped[str] = mapped_column(String(30), default="pending")
    onboarding_stage: Mapped[int] = mapped_column(Integer, default=1)
    onboarding_status: Mapped[str] = mapped_column(String(40), default="draft", index=True)
    registration_source: Mapped[str] = mapped_column(String(30), default="LEGACY_UNKNOWN", index=True)
    created_by_admin_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    updated_by_admin_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    terms_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    privacy_version: Mapped[str | None] = mapped_column(String(40), nullable=True)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    privacy_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    user: Mapped[User] = relationship(back_populates="profile", foreign_keys=[user_id])


class CustomerDocument(Base):
    __tablename__ = "customer_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    document_type: Mapped[str] = mapped_column(String(60), index=True)
    original_name: Mapped[str] = mapped_column(String(255))
    storage_name: Mapped[str] = mapped_column(String(255), unique=True)
    content: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    mime_type: Mapped[str] = mapped_column(String(120))
    size_bytes: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    uploaded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    supersedes_document_id: Mapped[int | None] = mapped_column(ForeignKey("customer_documents.id", ondelete="SET NULL"), nullable=True, index=True)
    document_side: Mapped[str] = mapped_column(String(12), default="single", index=True)
    submission_source: Mapped[str] = mapped_column(String(30), default="LEGACY_UNKNOWN", index=True)
    capture_session_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    captured_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    capture_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class IdentityCaptureSession(Base):
    __tablename__ = "identity_capture_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    document_type: Mapped[str] = mapped_column(String(60))
    document_side: Mapped[str] = mapped_column(String(12), default="single")
    source: Mapped[str] = mapped_column(String(30))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class KycRequirement(Base):
    __tablename__ = "kyc_requirements"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    category_code: Mapped[str] = mapped_column(String(80), default="all", index=True)
    requirement_type: Mapped[str] = mapped_column(String(40), default="information")
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    accepted_document_types_json: Mapped[str] = mapped_column(Text, default="[]")
    verification_method: Mapped[str] = mapped_column(String(50), default="manual_review")
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    applicable_product_ids_json: Mapped[str] = mapped_column(Text, default="[]")
    evidence_requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    validity_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reverification_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    effective_from: Mapped[str | None] = mapped_column(String(10), nullable=True)
    effective_to: Mapped[str | None] = mapped_column(String(10), nullable=True)
    published_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class KycReview(Base):
    __tablename__ = "kyc_reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(40), default="pending", index=True)
    assigned_reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    requested_information: Mapped[str | None] = mapped_column(Text, nullable=True)
    decision_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    branch_snapshot: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    category_snapshot: Mapped[str | None] = mapped_column(String(80), nullable=True)
    requirement_snapshot_json: Mapped[str] = mapped_column(Text, default="[]")
    decision_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    resubmission_count: Mapped[int] = mapped_column(Integer, default=0)


class KycReviewCheck(Base):
    __tablename__ = "kyc_review_checks"
    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("kyc_reviews.id", ondelete="CASCADE"), index=True)
    requirement_code: Mapped[str] = mapped_column(String(80), index=True)
    label: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(40), default="pending", index=True)
    evidence_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    mandatory: Mapped[bool] = mapped_column(Boolean, default=True)
    verification_method: Mapped[str] = mapped_column(String(50), default="manual_review")
    requirement_version: Mapped[int] = mapped_column(Integer, default=1)
    evidence_required: Mapped[bool] = mapped_column(Boolean, default=False)


class KycReviewHistory(Base):
    __tablename__ = "kyc_review_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("kyc_reviews.id", ondelete="CASCADE"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(60), index=True)
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class KycInformationRequest(Base):
    __tablename__ = "kyc_information_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("kyc_reviews.id", ondelete="CASCADE"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="open", index=True)
    response_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class KycExternalVerification(Base):
    __tablename__ = "kyc_external_verifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("kyc_reviews.id", ondelete="CASCADE"), index=True)
    check_id: Mapped[int | None] = mapped_column(ForeignKey("kyc_review_checks.id", ondelete="SET NULL"), nullable=True, index=True)
    provider_code: Mapped[str] = mapped_column(String(80))
    verification_type: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(30), default="unconfigured", index=True)
    provider_reference: Mapped[str | None] = mapped_column(String(160), nullable=True)
    result_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    requested_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class KycRequirementVersion(Base):
    __tablename__ = "kyc_requirement_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    requirement_id: Mapped[int] = mapped_column(ForeignKey("kyc_requirements.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    snapshot_json: Mapped[str] = mapped_column(Text)
    changed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class OnboardingProgress(Base):
    __tablename__ = "customer_onboarding_progress"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    current_step: Mapped[int] = mapped_column(Integer, default=2)
    completion_percent: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(40), default="draft", index=True)
    correction_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    draft_json: Mapped[str] = mapped_column(Text, default="{}")
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CustomerConsent(Base):
    __tablename__ = "customer_consents"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    consent_type: Mapped[str] = mapped_column(String(60))
    version: Mapped[str] = mapped_column(String(40))
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("customer_id", "consent_type", "version", name="uq_customer_consent_version"),)


class OnboardingSubmission(Base):
    __tablename__ = "customer_onboarding_submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), unique=True, index=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(40), default="submitted", index=True)
    declarations_json: Mapped[str] = mapped_column(Text, default="{}")
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CustomerNextOfKin(Base):
    __tablename__ = "customer_next_of_kin"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    relationship: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(32))
    alternative_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    address: Mapped[str] = mapped_column(Text)
    occupation: Mapped[str | None] = mapped_column(String(120), nullable=True)


class CustomerGuarantor(Base):
    __tablename__ = "customer_guarantors"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    full_name: Mapped[str] = mapped_column(String(160))
    relationship: Mapped[str] = mapped_column(String(80))
    phone: Mapped[str] = mapped_column(String(32))
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    address: Mapped[str] = mapped_column(Text)
    occupation: Mapped[str | None] = mapped_column(String(120), nullable=True)
    employer_or_business: Mapped[str | None] = mapped_column(String(160), nullable=True)
    consent_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    verification_status: Mapped[str] = mapped_column(String(30), default="pending")


class ReferenceState(Base):
    __tablename__ = "reference_states"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(10), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    local_governments: Mapped[list["ReferenceLocalGovernment"]] = relationship(cascade="all, delete-orphan", back_populates="state")


class ReferenceLocalGovernment(Base):
    __tablename__ = "reference_local_governments"
    id: Mapped[int] = mapped_column(primary_key=True)
    state_id: Mapped[int] = mapped_column(ForeignKey("reference_states.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    state: Mapped[ReferenceState] = relationship(back_populates="local_governments")
    __table_args__ = (UniqueConstraint("state_id", "name", name="uq_reference_lga_state_name"),)


class EmploymentCategory(Base):
    __tablename__ = "employment_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class BankReference(Base):
    __tablename__ = "reference_banks"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)


class ContactSubmission(Base):
    __tablename__ = "contact_submissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="new", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LoanProduct(Base):
    __tablename__ = "loan_products"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    min_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    max_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    annual_rate: Mapped[Decimal] = mapped_column(Numeric(8, 4), default=Decimal("0"))
    term_months: Mapped[int] = mapped_column(Integer, default=1)
    term_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    min_term_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_term_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    repayment_frequency: Mapped[str] = mapped_column(String(20), default="monthly")
    interest_method: Mapped[str] = mapped_column(String(30), default="flat")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class OfferLetterTemplate(Base):
    """An editable offer-letter template definition.

    Product assignments live in OfferLetterTemplateProduct so one template can
    be reused by several loan products without losing per-product defaults.
    """

    __tablename__ = "offer_letter_templates"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    document_type: Mapped[str] = mapped_column(String(40), default="offer_letter", index=True)
    assigned_product_id: Mapped[int | None] = mapped_column(ForeignKey("loan_products.id", ondelete="SET NULL"), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class OfferLetterTemplateProduct(Base):
    __tablename__ = "offer_letter_template_products"
    id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("offer_letter_templates.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("loan_products.id", ondelete="CASCADE"), index=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    assigned_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("template_id", "product_id", name="uq_offer_letter_template_product"),)


class OfferLetterTemplateVersion(Base):
    """Versioned editable content; published versions become immutable snapshots."""

    __tablename__ = "offer_letter_template_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("offer_letter_templates.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    content_html: Mapped[str] = mapped_column(Text)
    content_text: Mapped[str] = mapped_column(Text)
    content_hash: Mapped[str] = mapped_column(String(64))
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (UniqueConstraint("template_id", "version", name="uq_offer_letter_template_version"),)


class LoanProductConfiguration(Base):
    __tablename__ = "loan_product_configurations"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("loan_products.id", ondelete="CASCADE"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    category: Mapped[str] = mapped_column(String(60), default="general")
    rate_period: Mapped[str] = mapped_column(String(20), default="annual")
    min_term_months: Mapped[int] = mapped_column(Integer, default=1)
    max_term_months: Mapped[int] = mapped_column(Integer, default=1)
    repayment_frequencies_json: Mapped[str] = mapped_column(Text, default='["monthly"]')
    fees_json: Mapped[str] = mapped_column(Text, default="[]")
    penalties_json: Mapped[str] = mapped_column(Text, default="[]")
    eligibility_json: Mapped[str] = mapped_column(Text, default="{}")
    security_json: Mapped[str] = mapped_column(Text, default="{}")
    approval_json: Mapped[str] = mapped_column(Text, default="{}")
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class LoanProductVersion(Base):
    __tablename__ = "loan_product_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("loan_products.id", ondelete="RESTRICT"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    snapshot_json: Mapped[str] = mapped_column(Text)
    changed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    effective_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("product_id", "version", name="uq_loan_product_version"),)


class LoanApplication(Base):
    __tablename__ = "loan_applications"
    __table_args__ = (UniqueConstraint("applicant_id", "reference", name="uq_application_reference"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(30), index=True)
    applicant_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("loan_products.id", ondelete="RESTRICT"))
    initiated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    assigned_to_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    assigned_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assigned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    purpose: Mapped[str] = mapped_column(String(160), default="Loan application")
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    term_months: Mapped[int] = mapped_column(Integer)
    term_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    default_interest_rate: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    proposed_interest_rate: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    approved_interest_rate: Mapped[Decimal | None] = mapped_column(Numeric(8, 4), nullable=True)
    interest_adjustment_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    interest_adjustment_requested_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    interest_adjustment_approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    interest_adjustment_requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    interest_adjustment_approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    terms_version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(30), default="submitted", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class LoanApplicationDraft(Base):
    __tablename__ = "loan_application_drafts"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("loan_products.id", ondelete="RESTRICT"), nullable=True)
    data_json: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class LoanApplicationStatusHistory(Base):
    __tablename__ = "loan_application_status_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id", ondelete="CASCADE"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(30), nullable=True)
    to_status: Mapped[str] = mapped_column(String(30))
    changed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class LoanApplicationCorrection(Base):
    __tablename__ = "loan_application_corrections"
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id", ondelete="CASCADE"), index=True)
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reason: Mapped[str] = mapped_column(Text)
    requested_fields_json: Mapped[str] = mapped_column(Text, default="[]")
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    event_key: Mapped[str] = mapped_column(String(120), index=True)
    title: Mapped[str] = mapped_column(String(160))
    message: Mapped[str] = mapped_column(Text)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    __table_args__ = (UniqueConstraint("user_id", "event_key", name="uq_notification_user_event"),)


class EmailProviderConfig(Base):
    __tablename__ = "email_provider_configs"
    id: Mapped[int] = mapped_column(primary_key=True)
    provider_code: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(30), default="unconfigured")
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class EmailDelivery(Base):
    __tablename__ = "email_deliveries"
    id: Mapped[int] = mapped_column(primary_key=True)
    event_key: Mapped[str] = mapped_column(String(180), index=True)
    recipient_email: Mapped[str] = mapped_column(String(320), index=True)
    recipient_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    subject: Mapped[str] = mapped_column(String(255))
    html_body: Mapped[str] = mapped_column(Text)
    text_body: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(30), default="transactional", index=True)
    idempotency_key: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(30), default="queued", index=True)
    provider_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=5)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}")
    queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    next_attempt_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    bounced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    complained_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class EmailSuppression(Base):
    __tablename__ = "email_suppressions"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    reason: Mapped[str] = mapped_column(String(40), default="complaint")
    source: Mapped[str] = mapped_column(String(40), default="provider_webhook")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EmailWebhookEvent(Base):
    __tablename__ = "email_webhook_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    provider_code: Mapped[str] = mapped_column(String(40), index=True)
    external_event_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    event_type: Mapped[str] = mapped_column(String(80))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Department(Base):
    __tablename__ = "departments"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CommunicationPreference(Base):
    """Customer-owned channel and consent preferences for non-marketing messages."""

    __tablename__ = "communication_preferences"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    sms_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    whatsapp_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    in_app_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    whatsapp_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    whatsapp_uses_primary_phone: Mapped[bool] = mapped_column(Boolean, default=False)
    quiet_hours_start: Mapped[str | None] = mapped_column(String(5), nullable=True)
    quiet_hours_end: Mapped[str | None] = mapped_column(String(5), nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Africa/Lagos")
    transactional_consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CommunicationTemplate(Base):
    __tablename__ = "communication_templates"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    category: Mapped[str] = mapped_column(String(40), default="transactional", index=True)
    channel: Mapped[str] = mapped_column(String(24), default="email")
    subject: Mapped[str] = mapped_column(String(255), default="")
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    allowed_variables_json: Mapped[str] = mapped_column(Text, default="[]")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CommunicationTemplateVersion(Base):
    __tablename__ = "communication_template_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("communication_templates.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    subject: Mapped[str] = mapped_column(String(255), default="")
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="draft")
    changed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("template_id", "version", name="uq_communication_template_version"),)


class CommunicationRule(Base):
    __tablename__ = "communication_rules"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    kind: Mapped[str] = mapped_column(String(32), default="repayment_reminder", index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    days_offset: Mapped[int] = mapped_column(Integer, default=3)
    repeat_interval_days: Mapped[int] = mapped_column(Integer, default=1)
    send_time: Mapped[str] = mapped_column(String(5), default="08:00")
    timezone: Mapped[str] = mapped_column(String(64), default="Africa/Lagos")
    channels_json: Mapped[str] = mapped_column(Text, default='["in_app","email"]')
    template_code: Mapped[str] = mapped_column(String(120), default="repayment-reminder")
    max_per_obligation: Mapped[int] = mapped_column(Integer, default=1)
    overdue_aging_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    live_outbound_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CommunicationScheduledMessage(Base):
    __tablename__ = "communication_scheduled_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(40), default="transactional", index=True)
    template_code: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    subject: Mapped[str] = mapped_column(String(255), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    variables_json: Mapped[str] = mapped_column(Text, default="{}")
    channels_json: Mapped[str] = mapped_column(Text, default='["in_app"]')
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    status: Mapped[str] = mapped_column(String(24), default="scheduled", index=True)
    idempotency_key: Mapped[str] = mapped_column(String(180), unique=True, index=True)
    rule_id: Mapped[int | None] = mapped_column(ForeignKey("communication_rules.id", ondelete="SET NULL"), nullable=True, index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    obligation_key: Mapped[str | None] = mapped_column(String(180), nullable=True, index=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CommunicationMessage(Base):
    __tablename__ = "communication_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    scheduled_message_id: Mapped[int] = mapped_column(ForeignKey("communication_scheduled_messages.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str] = mapped_column(String(24), index=True)
    provider_code: Mapped[str | None] = mapped_column(String(40), nullable=True)
    provider_message_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="queued", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    queued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CommunicationRuleRun(Base):
    __tablename__ = "communication_rule_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    rule_id: Mapped[int] = mapped_column(ForeignKey("communication_rules.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    obligation_key: Mapped[str] = mapped_column(String(180))
    occurrence_key: Mapped[str] = mapped_column(String(180))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("rule_id", "user_id", "obligation_key", "occurrence_key", name="uq_communication_rule_run"),)


class CommunicationAutomationState(Base):
    """Singleton state written by the supervised communication service."""

    __tablename__ = "communication_automation_state"
    id: Mapped[int] = mapped_column(primary_key=True)
    automation_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    emergency_paused: Mapped[bool] = mapped_column(Boolean, default=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Africa/Lagos")
    worker_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    last_successful_evaluation_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_job_processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_evaluation_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class CommunicationSpecialDay(Base):
    """Administrator-approved recurring or one-off greeting occasion."""

    __tablename__ = "communication_special_days"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    occasion_date: Mapped[str] = mapped_column(String(10), index=True)
    send_time: Mapped[str] = mapped_column(String(5), default="08:00")
    timezone: Mapped[str] = mapped_column(String(64), default="Africa/Lagos")
    template_code: Mapped[str] = mapped_column(String(120))
    channels_json: Mapped[str] = mapped_column(Text, default='["in_app","email"]')
    recurrence: Mapped[str] = mapped_column(String(16), default="annual")
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Permission(Base):
    __tablename__ = "permissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    module: Mapped[str] = mapped_column(String(60), index=True)


class RolePermission(Base):
    __tablename__ = "role_permissions"
    id: Mapped[int] = mapped_column(primary_key=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), index=True)
    permission_id: Mapped[int] = mapped_column(ForeignKey("permissions.id", ondelete="CASCADE"), index=True)
    __table_args__ = (UniqueConstraint("role_id", "permission_id", name="uq_role_permission"),)


class UserRole(Base):
    __tablename__ = "user_roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), index=True)
    assigned_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_user_role"),)


class Module(Base):
    """Database-backed feature registry used by both portals and the API."""

    __tablename__ = "modules"
    id: Mapped[int] = mapped_column(primary_key=True)
    module_key: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    module_name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    parent_module_id: Mapped[int | None] = mapped_column(ForeignKey("modules.id", ondelete="SET NULL"), nullable=True, index=True)
    category: Mapped[str] = mapped_column(String(60), default="operations", index=True)
    icon: Mapped[str] = mapped_column(String(60), default="grid")
    admin_route: Mapped[str | None] = mapped_column(String(180), nullable=True)
    customer_route: Mapped[str | None] = mapped_column(String(180), nullable=True)
    supports_admin_portal: Mapped[bool] = mapped_column(Boolean, default=False)
    supports_customer_portal: Mapped[bool] = mapped_column(Boolean, default=False)
    admin_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    customer_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    operational_status: Mapped[str] = mapped_column(String(24), default="enabled", index=True)
    implementation_status: Mapped[str] = mapped_column(String(32), default="operational", index=True)
    is_protected: Mapped[bool] = mapped_column(Boolean, default=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, index=True)
    configuration: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    version: Mapped[int] = mapped_column(Integer, default=1)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ModuleDependency(Base):
    __tablename__ = "module_dependencies"
    id: Mapped[int] = mapped_column(primary_key=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("modules.id", ondelete="CASCADE"), index=True)
    dependency_module_id: Mapped[int] = mapped_column(ForeignKey("modules.id", ondelete="CASCADE"), index=True)
    dependency_type: Mapped[str] = mapped_column(String(24), default="required")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("module_id", "dependency_module_id", name="uq_module_dependency"),)


class ModuleHistory(Base):
    __tablename__ = "module_history"
    id: Mapped[int] = mapped_column(primary_key=True)
    module_id: Mapped[int] = mapped_column(ForeignKey("modules.id", ondelete="CASCADE"), index=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(40))
    previous_configuration: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    new_configuration: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    reason: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class StaffProfile(Base):
    __tablename__ = "staff_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    staff_reference: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    job_designation: Mapped[str | None] = mapped_column(String(120), nullable=True)
    other_names: Mapped[str | None] = mapped_column(String(120), nullable=True)
    employment_status: Mapped[str] = mapped_column(String(30), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CollectionAgentProfile(Base):
    """Collection responsibilities attached to an existing staff account.

    Authentication remains owned by ``users``.  This profile only stores
    collection-specific operational data and therefore cannot create a second
    password or login identity for the same person.
    """

    __tablename__ = "collection_agent_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    agent_reference: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    authorized_branches_json: Mapped[str] = mapped_column(Text, default="[]")
    supervisor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class LoanOffer(Base):
    __tablename__ = "loan_offers"
    id: Mapped[int] = mapped_column(primary_key=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id", ondelete="RESTRICT"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    offer_template_id: Mapped[int | None] = mapped_column(ForeignKey("offer_letter_templates.id", ondelete="SET NULL"), nullable=True, index=True)
    offer_template_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    principal: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    interest_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    total_repayable: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    installment_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(24), default="issued", index=True)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class LoanOfferDocument(Base):
    """Immutable rendered offer snapshot stored outside the public web root."""

    __tablename__ = "loan_offer_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("loan_offers.id", ondelete="RESTRICT"), index=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id", ondelete="RESTRICT"), index=True)
    offer_version: Mapped[int] = mapped_column(Integer)
    offer_reference: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    template_version: Mapped[str] = mapped_column(String(60))
    storage_name: Mapped[str] = mapped_column(String(255), unique=True)
    mime_type: Mapped[str] = mapped_column(String(120), default="application/pdf")
    sha256: Mapped[str] = mapped_column(String(64))
    snapshot_json: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="generated", index=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    generated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    __table_args__ = (UniqueConstraint("offer_id", "offer_version", name="uq_offer_document_version"),)


class LoanOfferAcceptance(Base):
    __tablename__ = "loan_offer_acceptances"
    id: Mapped[int] = mapped_column(primary_key=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("loan_offers.id", ondelete="RESTRICT"), unique=True, index=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    offer_reference: Mapped[str] = mapped_column(String(60))
    offer_version: Mapped[int] = mapped_column(Integer)
    template_version: Mapped[str] = mapped_column(String(60))
    original_document_sha256: Mapped[str] = mapped_column(String(64))
    signature_method: Mapped[str] = mapped_column(String(24))
    typed_signature: Mapped[str | None] = mapped_column(String(160), nullable=True)
    signature_storage_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    acceptance_declaration: Mapped[str] = mapped_column(Text)
    acceptance_reference: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    status: Mapped[str] = mapped_column(String(24), default="accepted", index=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)


class LoanOfferAcceptedDocument(Base):
    __tablename__ = "loan_offer_accepted_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    acceptance_id: Mapped[int] = mapped_column(ForeignKey("loan_offer_acceptances.id", ondelete="RESTRICT"), unique=True, index=True)
    offer_id: Mapped[int] = mapped_column(ForeignKey("loan_offers.id", ondelete="RESTRICT"), index=True)
    storage_name: Mapped[str] = mapped_column(String(255), unique=True)
    mime_type: Mapped[str] = mapped_column(String(120), default="application/pdf")
    sha256: Mapped[str] = mapped_column(String(64))
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Loan(Base):
    __tablename__ = "loans"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    application_id: Mapped[int] = mapped_column(ForeignKey("loan_applications.id", ondelete="RESTRICT"), unique=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("loan_products.id", ondelete="RESTRICT"))
    principal: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    interest_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    total_repayable: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    principal_outstanding: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    interest_outstanding: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    term_months: Mapped[int] = mapped_column(Integer)
    term_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    repayment_frequency: Mapped[str] = mapped_column(String(20), default="monthly")
    status: Mapped[str] = mapped_column(String(24), default="active", index=True)
    disbursed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    schedule_version: Mapped[int] = mapped_column(Integer, default=1)
    installments: Mapped[list["LoanInstallment"]] = relationship(back_populates="loan", cascade="all, delete-orphan", order_by="LoanInstallment.installment_number")
    __table_args__ = (
        CheckConstraint("principal >= 0", name="ck_loans_principal_nonnegative"),
        CheckConstraint("principal_outstanding >= 0", name="ck_loans_principal_outstanding_nonnegative"),
        CheckConstraint("interest_outstanding >= 0", name="ck_loans_interest_outstanding_nonnegative"),
    )


class LoanSettlement(Base):
    """Immutable financial closure snapshot for a fully satisfied loan."""

    __tablename__ = "loan_settlements"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    settlement_type: Mapped[str] = mapped_column(String(32), default="normal", index=True)
    status: Mapped[str] = mapped_column(String(24), default="settled", index=True)
    settlement_date: Mapped[str] = mapped_column(String(10), index=True)
    original_principal: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    principal_repaid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    interest_repaid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    fees_repaid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    penalties_repaid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    total_repaid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    excess_payment: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    outstanding_balance: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    statement_status: Mapped[str] = mapped_column(String(24), default="available")
    clearance_status: Mapped[str] = mapped_column(String(24), default="not_configured")
    validation_json: Mapped[str] = mapped_column(Text, default="[]")
    calculation_json: Mapped[str] = mapped_column(Text, default="{}")
    finalized_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reopened_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reopened_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class SettlementRequest(Base):
    __tablename__ = "settlement_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    proposed_settlement_date: Mapped[str] = mapped_column(String(10))
    reason: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="requested", index=True)
    quoted_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    quote_expires_at: Mapped[str | None] = mapped_column(String(10), nullable=True)
    calculation_json: Mapped[str] = mapped_column(Text, default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class SettlementDocument(Base):
    __tablename__ = "settlement_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    settlement_id: Mapped[int] = mapped_column(ForeignKey("loan_settlements.id", ondelete="RESTRICT"), index=True)
    reference: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    document_type: Mapped[str] = mapped_column(String(32), index=True)
    status: Mapped[str] = mapped_column(String(24), default="issued", index=True)
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    storage_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    mime_type: Mapped[str] = mapped_column(String(80), default="application/pdf")
    template_id: Mapped[int | None] = mapped_column(ForeignKey("offer_letter_templates.id", ondelete="SET NULL"), nullable=True)
    template_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    generated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class LoanInstallment(Base):
    __tablename__ = "loan_installments"
    id: Mapped[int] = mapped_column(primary_key=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    installment_number: Mapped[int] = mapped_column(Integer)
    due_date: Mapped[str] = mapped_column(String(10))
    principal_due: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    interest_due: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    principal_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    interest_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    fee_due: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    penalty_due: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    fee_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    penalty_paid: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="due", index=True)
    loan: Mapped[Loan] = relationship(back_populates="installments")
    __table_args__ = (UniqueConstraint("loan_id", "installment_number", name="uq_loan_installment_number"),)


class Repayment(Base):
    __tablename__ = "repayments"
    id: Mapped[int] = mapped_column(primary_key=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    interest_allocated: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    principal_allocated: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    fee_allocated: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    penalty_allocated: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    unallocated_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    payment_method: Mapped[str] = mapped_column(String(30), default="cash")
    payment_date: Mapped[str] = mapped_column(String(10), default=lambda: utcnow().date().isoformat())
    transaction_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    narration: Mapped[str] = mapped_column(Text, default="")
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    collection_agent_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    verification_status: Mapped[str] = mapped_column(String(30), default="confirmed", index=True)
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    receipt_reference: Mapped[str | None] = mapped_column(String(60), unique=True, nullable=True)
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reversal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="confirmed", index=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    recorded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))


class RepaymentAllocation(Base):
    __tablename__ = "repayment_allocations"
    id: Mapped[int] = mapped_column(primary_key=True)
    repayment_id: Mapped[int] = mapped_column(ForeignKey("repayments.id", ondelete="RESTRICT"), index=True)
    installment_id: Mapped[int | None] = mapped_column(ForeignKey("loan_installments.id", ondelete="SET NULL"), nullable=True, index=True)
    principal_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    interest_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    fee_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    penalty_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class UnappliedCredit(Base):
    __tablename__ = "unapplied_credits"
    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    loan_id: Mapped[int | None] = mapped_column(ForeignKey("loans.id", ondelete="SET NULL"), nullable=True, index=True)
    repayment_id: Mapped[int] = mapped_column(ForeignKey("repayments.id", ondelete="RESTRICT"), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    amount_applied: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(24), default="available", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RepaymentImport(Base):
    __tablename__ = "repayment_imports"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    filename: Mapped[str] = mapped_column(String(255))
    file_type: Mapped[str] = mapped_column(String(20), default="csv")
    source: Mapped[str] = mapped_column(String(40), default="bulk_upload")
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(30), default="draft", index=True)
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    valid_rows: Mapped[int] = mapped_column(Integer, default=0)
    invalid_rows: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_rows: Mapped[int] = mapped_column(Integer, default=0)
    posted_rows: Mapped[int] = mapped_column(Integer, default=0)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    valid_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    error_report_json: Mapped[str] = mapped_column(Text, default="[]")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RepaymentImportRow(Base):
    __tablename__ = "repayment_import_rows"
    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int] = mapped_column(ForeignKey("repayment_imports.id", ondelete="CASCADE"), index=True)
    row_number: Mapped[int] = mapped_column(Integer)
    customer_reference: Mapped[str | None] = mapped_column(String(80), nullable=True)
    loan_reference: Mapped[str] = mapped_column(String(40), index=True)
    loan_id: Mapped[int | None] = mapped_column(ForeignKey("loans.id", ondelete="SET NULL"), nullable=True, index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    payment_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    payment_method: Mapped[str] = mapped_column(String(30), default="bank_transfer")
    transaction_reference: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    employer_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    agent_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    narration: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="valid", index=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    repayment_id: Mapped[int | None] = mapped_column(ForeignKey("repayments.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("import_id", "row_number", name="uq_repayment_import_row"),)


class CollectionAssignment(Base):
    __tablename__ = "collection_assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    agent_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True, index=True)
    loan_id: Mapped[int | None] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), nullable=True, index=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    collection_area: Mapped[str | None] = mapped_column(String(160), nullable=True)
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(24), default="active", index=True)
    assigned_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    assigned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    effective_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    end_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    reassignment_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class RecoveryCase(Base):
    __tablename__ = "recovery_cases"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(24), default="open", index=True)
    assigned_officer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_reason: Mapped[str | None] = mapped_column(Text, nullable=True)


class RecoveryActivity(Base):
    __tablename__ = "recovery_activities"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("recovery_cases.id", ondelete="CASCADE"), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    activity_type: Mapped[str] = mapped_column(String(40), default="note")
    outcome: Mapped[str | None] = mapped_column(String(80), nullable=True)
    remarks: Mapped[str] = mapped_column(Text, default="")
    next_follow_up_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class RecoveryPromise(Base):
    __tablename__ = "recovery_promises"
    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("recovery_cases.id", ondelete="CASCADE"), index=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    promised_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    promised_date: Mapped[str] = mapped_column(String(10), index=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    remarks: Mapped[str] = mapped_column(Text, default="")
    recorded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    fulfilled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AgentRemittance(Base):
    __tablename__ = "agent_remittances"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    agent_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    collection_period_start: Mapped[str | None] = mapped_column(String(10), nullable=True)
    collection_period_end: Mapped[str | None] = mapped_column(String(10), nullable=True)
    total_collections: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    amount_remitted: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    remittance_date: Mapped[str] = mapped_column(String(10))
    payment_method: Mapped[str] = mapped_column(String(30), default="bank_transfer")
    receiving_account: Mapped[str | None] = mapped_column(String(120), nullable=True)
    transaction_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    discrepancy_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class EmployerRemittance(Base):
    __tablename__ = "employer_remittances"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    employer_reference: Mapped[str] = mapped_column(String(160), index=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    remittance_date: Mapped[str] = mapped_column(String(10))
    amount_received: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    amount_allocated: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    unallocated_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    transaction_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class RepaymentReconciliation(Base):
    __tablename__ = "repayment_reconciliations"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    channel: Mapped[str] = mapped_column(String(30), index=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True)
    receiving_account: Mapped[str | None] = mapped_column(String(120), nullable=True)
    period_start: Mapped[str] = mapped_column(String(10))
    period_end: Mapped[str] = mapped_column(String(10))
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    received_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    matched_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    unmatched_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(30), default="unreconciled", index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class RepaymentSetting(Base):
    __tablename__ = "repayment_settings"
    id: Mapped[int] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    value_json: Mapped[str] = mapped_column(Text, default="{}")
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class InterestAdjustment(Base):
    __tablename__ = "interest_adjustments"
    id: Mapped[int] = mapped_column(primary_key=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    initiated_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    old_interest_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    new_interest_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    old_outstanding_interest: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    new_outstanding_interest: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    proposed_rate: Mapped[Decimal] = mapped_column(Numeric(8, 4))
    reason: Mapped[str] = mapped_column(Text)
    effective_date: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(24), default="submitted", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    applied_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Disbursement(Base):
    __tablename__ = "disbursements"
    id: Mapped[int] = mapped_column(primary_key=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), unique=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(20), default="confirmed", index=True)
    confirmed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    recorded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))


class LedgerAccount(Base):
    __tablename__ = "ledger_accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    account_type: Mapped[str] = mapped_column(String(30))
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("ledger_accounts.id", ondelete="SET NULL"), nullable=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    normal_balance: Mapped[str] = mapped_column(String(10), default="debit")
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    posting_allowed: Mapped[bool] = mapped_column(Boolean, default=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)


class JournalEntry(Base):
    __tablename__ = "journal_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    description: Mapped[str] = mapped_column(Text)
    source_type: Mapped[str] = mapped_column(String(40))
    source_id: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(24), default="posted", index=True)
    posting_date: Mapped[str | None] = mapped_column(String(10), nullable=True, index=True)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class JournalLine(Base):
    __tablename__ = "journal_lines"
    id: Mapped[int] = mapped_column(primary_key=True)
    journal_entry_id: Mapped[int] = mapped_column(ForeignKey("journal_entries.id", ondelete="RESTRICT"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("ledger_accounts.id", ondelete="RESTRICT"))
    loan_id: Mapped[int | None] = mapped_column(ForeignKey("loans.id", ondelete="SET NULL"), nullable=True)
    debit: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    credit: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    __table_args__ = (
        CheckConstraint("debit >= 0 AND credit >= 0", name="ck_journal_line_nonnegative"),
        CheckConstraint("NOT (debit > 0 AND credit > 0)", name="ck_journal_line_one_side"),
    )


class AccountingPeriod(Base):
    __tablename__ = "accounting_periods"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    year: Mapped[int] = mapped_column(Integer)
    month: Mapped[int] = mapped_column(Integer)
    starts_on: Mapped[str] = mapped_column(String(10))
    ends_on: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(20), default="open", index=True)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AccountingMapping(Base):
    __tablename__ = "accounting_mappings"
    id: Mapped[int] = mapped_column(primary_key=True)
    event_key: Mapped[str] = mapped_column(String(80), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    debit_account_id: Mapped[int] = mapped_column(ForeignKey("ledger_accounts.id", ondelete="RESTRICT"))
    credit_account_id: Mapped[int] = mapped_column(ForeignKey("ledger_accounts.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    __table_args__ = (UniqueConstraint("event_key", "version", name="uq_accounting_mapping_version"),)


class BankAccount(Base):
    __tablename__ = "bank_accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    bank_name: Mapped[str] = mapped_column(String(120))
    masked_account_number: Mapped[str] = mapped_column(String(40))
    account_type: Mapped[str] = mapped_column(String(30), default="bank")
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    ledger_account_id: Mapped[int] = mapped_column(ForeignKey("ledger_accounts.id", ondelete="RESTRICT"))
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class BankStatementImport(Base):
    __tablename__ = "bank_statement_imports"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    bank_account_id: Mapped[int] = mapped_column(ForeignKey("bank_accounts.id", ondelete="RESTRICT"), index=True)
    filename: Mapped[str] = mapped_column(String(255))
    statement_period_start: Mapped[str | None] = mapped_column(String(10), nullable=True)
    statement_period_end: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(String(24), default="validated", index=True)
    total_records: Mapped[int] = mapped_column(Integer, default=0)
    valid_records: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_records: Mapped[int] = mapped_column(Integer, default=0)
    invalid_records: Mapped[int] = mapped_column(Integer, default=0)
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class BankStatementTransaction(Base):
    __tablename__ = "bank_statement_transactions"
    id: Mapped[int] = mapped_column(primary_key=True)
    import_id: Mapped[int] = mapped_column(ForeignKey("bank_statement_imports.id", ondelete="CASCADE"), index=True)
    transaction_date: Mapped[str] = mapped_column(String(10), index=True)
    value_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    transaction_reference: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    debit_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    credit_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    running_balance: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(24), default="unmatched", index=True)
    duplicate_of_id: Mapped[int | None] = mapped_column(ForeignKey("bank_statement_transactions.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("import_id", "fingerprint", name="uq_bank_statement_import_fingerprint"),)


class ReconciliationMatch(Base):
    __tablename__ = "reconciliation_matches"
    id: Mapped[int] = mapped_column(primary_key=True)
    bank_transaction_id: Mapped[int] = mapped_column(ForeignKey("bank_statement_transactions.id", ondelete="RESTRICT"), index=True)
    source_type: Mapped[str] = mapped_column(String(40), index=True)
    source_id: Mapped[str] = mapped_column(String(80), index=True)
    match_type: Mapped[str] = mapped_column(String(30))
    confidence: Mapped[str] = mapped_column(String(24), default="possible")
    allocated_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(24), default="suggested", index=True)
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class RefundRequest(Base):
    __tablename__ = "refund_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    loan_id: Mapped[int | None] = mapped_column(ForeignKey("loans.id", ondelete="SET NULL"), nullable=True, index=True)
    repayment_id: Mapped[int | None] = mapped_column(ForeignKey("repayments.id", ondelete="SET NULL"), nullable=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(32), default="identified", index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    payment_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CollateralReleaseRequest(Base):
    __tablename__ = "collateral_release_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    status: Mapped[str] = mapped_column(String(32), default="pending_release", index=True)
    reason: Mapped[str] = mapped_column(Text, default="")
    supporting_documents_json: Mapped[str] = mapped_column(Text, default="[]")
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SettlementQuotation(Base):
    __tablename__ = "settlement_quotations"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    settlement_request_id: Mapped[int] = mapped_column(ForeignKey("settlement_requests.id", ondelete="RESTRICT"), index=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    proposed_settlement_date: Mapped[str] = mapped_column(String(10))
    expires_at: Mapped[str | None] = mapped_column(String(10), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    accepted_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SettlementPolicy(Base):
    __tablename__ = "settlement_policies"
    id: Mapped[int] = mapped_column(primary_key=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("loan_products.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(20), default="draft", index=True)
    eligibility: Mapped[str] = mapped_column(String(40), default="not_configured")
    calculation_method: Mapped[str] = mapped_column(String(40), default="contractual_balance")
    future_interest_treatment: Mapped[str] = mapped_column(String(40), default="not_configured")
    rebate_percent: Mapped[Decimal] = mapped_column(Numeric(8, 4), default=Decimal("0"))
    settlement_charge: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    waiver_approval_required: Mapped[bool] = mapped_column(Boolean, default=True)
    quotation_validity_days: Mapped[int] = mapped_column(Integer, default=0)
    approval_required: Mapped[bool] = mapped_column(Boolean, default=True)
    rules_json: Mapped[str] = mapped_column(Text, default="{}")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (UniqueConstraint("product_id", "version", name="uq_settlement_policy_version"),)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(120), index=True)
    entity_type: Mapped[str] = mapped_column(String(80))
    entity_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    outcome: Mapped[str] = mapped_column(String(30), default="success")
    details: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class CreditAssessmentCategory(Base):
    __tablename__ = "credit_assessment_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    requirements_json: Mapped[str] = mapped_column(Text, default="{}")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CreditAssessmentTemplate(Base):
    __tablename__ = "credit_assessment_templates"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    criteria_json: Mapped[str] = mapped_column(Text, default="[]")
    risk_rules_json: Mapped[str] = mapped_column(Text, default="[]")
    assessment_information_json: Mapped[str] = mapped_column(Text, default="[]")
    supporting_documents_json: Mapped[str] = mapped_column(Text, default="[]")
    verification_requirements_json: Mapped[str] = mapped_column(Text, default="[]")
    eligibility_rules_json: Mapped[str] = mapped_column(Text, default="[]")
    precautions_json: Mapped[str] = mapped_column(Text, default="[]")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    published_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CreditAssessmentTemplateAssignment(Base):
    __tablename__ = "credit_assessment_template_assignments"
    id: Mapped[int] = mapped_column(primary_key=True)
    template_id: Mapped[int] = mapped_column(ForeignKey("credit_assessment_templates.id", ondelete="CASCADE"), index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("loan_products.id", ondelete="CASCADE"), nullable=True, index=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("credit_assessment_categories.id", ondelete="CASCADE"), nullable=True, index=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("template_id", "product_id", "category_id", name="uq_credit_assessment_template_assignment"),)


class ThriftPackage(Base):
    __tablename__ = "thrift_packages"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    thrift_type: Mapped[str] = mapped_column(String(20), index=True)
    default_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    allow_custom_amount: Mapped[bool] = mapped_column(Boolean, default=False)
    minimum_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    maximum_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    frequency: Mapped[str] = mapped_column(String(20), default="monthly")
    contribution_periods: Mapped[int] = mapped_column(Integer, default=1)
    participant_capacity: Mapped[int | None] = mapped_column(Integer, nullable=True)
    automatic_group_creation: Mapped[bool] = mapped_column(Boolean, default=True)
    service_charge_percent: Mapped[Decimal] = mapped_column(Numeric(8, 4), default=Decimal("0"))
    grace_period_days: Mapped[int] = mapped_column(Integer, default=0)
    enrolment_mode: Mapped[str] = mapped_column(String(24), default="automatic")
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    registration_open: Mapped[str | None] = mapped_column(String(10), nullable=True)
    registration_close: Mapped[str | None] = mapped_column(String(10), nullable=True)
    rotation_start_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    payment_methods_json: Mapped[str] = mapped_column(Text, default="[]")
    eligibility_json: Mapped[str] = mapped_column(Text, default="{}")
    terms: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    updated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ThriftPackageVersion(Base):
    __tablename__ = "thrift_package_versions"
    id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("thrift_packages.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("package_id", "version", name="uq_thrift_package_version"),)


class ThriftRotationGroup(Base):
    __tablename__ = "thrift_rotation_groups"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("thrift_packages.id", ondelete="RESTRICT"), index=True)
    package_version: Mapped[int] = mapped_column(Integer, default=1)
    branch: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    capacity: Mapped[int] = mapped_column(Integer)
    contribution_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    frequency: Mapped[str] = mapped_column(String(20), default="monthly")
    registration_close: Mapped[str | None] = mapped_column(String(10), nullable=True)
    start_date: Mapped[str | None] = mapped_column(String(10), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="open_for_enrolment", index=True)
    allocation_status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    allocation_locked: Mapped[bool] = mapped_column(Boolean, default=False)
    auto_created: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ThriftAccount(Base):
    __tablename__ = "thrift_accounts"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("thrift_packages.id", ondelete="RESTRICT"), index=True)
    package_version: Mapped[int] = mapped_column(Integer, default=1)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("thrift_rotation_groups.id", ondelete="SET NULL"), nullable=True, index=True)
    thrift_type: Mapped[str] = mapped_column(String(20), index=True)
    contribution_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    frequency: Mapped[str] = mapped_column(String(20), default="monthly")
    contribution_periods: Mapped[int] = mapped_column(Integer, default=1)
    target_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    start_date: Mapped[str] = mapped_column(String(10), index=True)
    maturity_date: Mapped[str] = mapped_column(String(10), index=True)
    status: Mapped[str] = mapped_column(String(24), default="active", index=True)
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    collection_agent_id: Mapped[int | None] = mapped_column(ForeignKey("collection_agent_profiles.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ThriftGroupMember(Base):
    __tablename__ = "thrift_group_members"
    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("thrift_rotation_groups.id", ondelete="CASCADE"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("thrift_accounts.id", ondelete="RESTRICT"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(24), default="confirmed", index=True)
    payout_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (
        UniqueConstraint("group_id", "customer_id", name="uq_thrift_group_customer"),
        UniqueConstraint("group_id", "payout_position", name="uq_thrift_group_position"),
    )


class ThriftContributionSchedule(Base):
    __tablename__ = "thrift_contribution_schedules"
    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("thrift_accounts.id", ondelete="CASCADE"), index=True)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("thrift_rotation_groups.id", ondelete="SET NULL"), nullable=True, index=True)
    period_number: Mapped[int] = mapped_column(Integer)
    rotation_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expected_date: Mapped[str] = mapped_column(String(10), index=True)
    expected_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    verified_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(24), default="upcoming", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("account_id", "period_number", name="uq_thrift_schedule_account_period"),)


class ThriftContribution(Base):
    __tablename__ = "thrift_contributions"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("thrift_accounts.id", ondelete="RESTRICT"), index=True)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("thrift_rotation_groups.id", ondelete="SET NULL"), nullable=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    payment_date: Mapped[str] = mapped_column(String(10), index=True)
    payment_method: Mapped[str] = mapped_column(String(30), default="cash")
    transaction_reference: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    supporting_evidence: Mapped[str | None] = mapped_column(Text, nullable=True)
    collection_agent_id: Mapped[int | None] = mapped_column(ForeignKey("collection_agent_profiles.id", ondelete="SET NULL"), nullable=True)
    recorded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    verification_status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    __table_args__ = (CheckConstraint("amount > 0", name="ck_thrift_contribution_positive"),)


class ThriftContributionAllocation(Base):
    __tablename__ = "thrift_contribution_allocations"
    id: Mapped[int] = mapped_column(primary_key=True)
    contribution_id: Mapped[int] = mapped_column(ForeignKey("thrift_contributions.id", ondelete="RESTRICT"), index=True)
    schedule_id: Mapped[int] = mapped_column(ForeignKey("thrift_contribution_schedules.id", ondelete="RESTRICT"), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("contribution_id", "schedule_id", name="uq_thrift_contribution_schedule_allocation"),)


class ThriftRotationSchedule(Base):
    __tablename__ = "thrift_rotation_schedules"
    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("thrift_rotation_groups.id", ondelete="CASCADE"), index=True)
    rotation_number: Mapped[int] = mapped_column(Integer)
    period_start: Mapped[str] = mapped_column(String(10))
    due_date: Mapped[str] = mapped_column(String(10))
    payout_date: Mapped[str] = mapped_column(String(10))
    recipient_member_id: Mapped[int] = mapped_column(ForeignKey("thrift_group_members.id", ondelete="RESTRICT"))
    expected_per_member: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    expected_gross: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    verified_group_collection: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    outstanding_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    status: Mapped[str] = mapped_column(String(32), default="upcoming", index=True)
    payout_status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("group_id", "rotation_number", name="uq_thrift_rotation_number"),)


class ThriftPayout(Base):
    __tablename__ = "thrift_payouts"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("thrift_accounts.id", ondelete="RESTRICT"), index=True)
    group_id: Mapped[int | None] = mapped_column(ForeignKey("thrift_rotation_groups.id", ondelete="SET NULL"), nullable=True, index=True)
    rotation_schedule_id: Mapped[int | None] = mapped_column(ForeignKey("thrift_rotation_schedules.id", ondelete="SET NULL"), nullable=True, unique=True)
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    service_charge: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    net_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    confirmed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class ThriftDefaultRecord(Base):
    __tablename__ = "thrift_default_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("thrift_accounts.id", ondelete="RESTRICT"), index=True)
    schedule_id: Mapped[int | None] = mapped_column(ForeignKey("thrift_contribution_schedules.id", ondelete="SET NULL"), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(24), default="open", index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CreditAssessment(Base):
    __tablename__ = "credit_assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    application_id: Mapped[int | None] = mapped_column(ForeignKey("loan_applications.id", ondelete="SET NULL"), nullable=True, index=True)
    product_id: Mapped[int | None] = mapped_column(ForeignKey("loan_products.id", ondelete="SET NULL"), nullable=True, index=True)
    template_id: Mapped[int | None] = mapped_column(ForeignKey("credit_assessment_templates.id", ondelete="SET NULL"), nullable=True)
    template_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    mode: Mapped[str] = mapped_column(String(24), default="general", index=True)
    status: Mapped[str] = mapped_column(String(32), default="completed", index=True)
    customer_category: Mapped[str] = mapped_column(String(60), default="unknown", index=True)
    score: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    risk_level: Mapped[str] = mapped_column(String(24), default="unassessed", index=True)
    recommendation: Mapped[str] = mapped_column(String(40), default="insufficient_information", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    input_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    result_snapshot_json: Mapped[str] = mapped_column(Text, default="{}")
    triggered_by: Mapped[str] = mapped_column(String(60), default="manual")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class CreditAssessmentReview(Base):
    __tablename__ = "credit_assessment_reviews"
    id: Mapped[int] = mapped_column(primary_key=True)
    assessment_id: Mapped[int] = mapped_column(ForeignKey("credit_assessments.id", ondelete="CASCADE"), index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    decision: Mapped[str] = mapped_column(String(40))
    reason: Mapped[str] = mapped_column(Text)
    override: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class CreditAssessmentPolicyConfig(Base):
    """Versioned configurable records used by the assessment administration UI.

    The engine intentionally consumes only published records.  Draft and
    archived configurations remain available for review and audit without
    changing historical assessment snapshots.
    """

    __tablename__ = "credit_assessment_policy_configs"
    id: Mapped[int] = mapped_column(primary_key=True)
    config_type: Mapped[str] = mapped_column(String(50), index=True)
    name: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    version: Mapped[int] = mapped_column(Integer, default=1)
    payload_json: Mapped[str] = mapped_column(Text, default="{}")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    published_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ThemeSetting(Base):
    __tablename__ = "theme_settings"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), default="Emerald Navy")
    light_json: Mapped[str] = mapped_column(Text, default="{}")
    dark_json: Mapped[str] = mapped_column(Text, default="{}")
    published: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Property(Base):
    __tablename__ = "properties"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(40), default="residential", index=True)
    status: Mapped[str] = mapped_column(String(32), default="draft", index=True)
    location: Mapped[str] = mapped_column(String(240), default="")
    city: Mapped[str] = mapped_column(String(80), default="")
    state: Mapped[str] = mapped_column(String(80), default="")
    price: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    deposit_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("20"))
    duration_months: Mapped[int] = mapped_column(Integer, default=12)
    image_url: Mapped[str] = mapped_column(String(1000), default="")
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PropertyMedia(Base):
    __tablename__ = "property_media"
    id: Mapped[int] = mapped_column(primary_key=True)
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id", ondelete="CASCADE"), index=True)
    media_type: Mapped[str] = mapped_column(String(24), default="image")
    category: Mapped[str] = mapped_column(String(40), default="other", index=True)
    url: Mapped[str] = mapped_column(String(1000))
    title: Mapped[str] = mapped_column(String(180), default="")
    caption: Mapped[str] = mapped_column(String(500), default="")
    alt_text: Mapped[str] = mapped_column(String(240), default="")
    is_cover: Mapped[bool] = mapped_column(Boolean, default=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PropertyApplication(Base):
    __tablename__ = "property_applications"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id", ondelete="RESTRICT"), index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    loan_product_id: Mapped[int | None] = mapped_column(ForeignKey("loan_products.id", ondelete="SET NULL"), nullable=True, index=True)
    loan_application_id: Mapped[int | None] = mapped_column(ForeignKey("loan_applications.id", ondelete="SET NULL"), nullable=True, index=True)
    purchase_model: Mapped[str] = mapped_column(String(24), default="instalment")
    proposed_price: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    initial_deposit: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(32), default="submitted", index=True)
    notes: Mapped[str] = mapped_column(Text, default="")
    reviewed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class PropertyPurchase(Base):
    __tablename__ = "property_purchases"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id", ondelete="RESTRICT"), index=True)
    application_id: Mapped[int | None] = mapped_column(ForeignKey("property_applications.id", ondelete="SET NULL"), nullable=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    purchase_model: Mapped[str] = mapped_column(String(24), default="instalment")
    agreed_price: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    initial_deposit: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(32), default="reserved", index=True)
    reservation_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    loan_application_id: Mapped[int | None] = mapped_column(ForeignKey("loan_applications.id", ondelete="SET NULL"), nullable=True, index=True)
    documents_issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    handover_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finalised_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    finalised_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sale_reference: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class PropertyFinancingOption(Base):
    __tablename__ = "property_financing_options"
    id: Mapped[int] = mapped_column(primary_key=True)
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id", ondelete="CASCADE"), index=True)
    loan_product_id: Mapped[int] = mapped_column(ForeignKey("loan_products.id", ondelete="RESTRICT"), index=True)
    minimum_deposit: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"))
    maximum_financing: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    minimum_term_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    maximum_term_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    required_documents_json: Mapped[str] = mapped_column(Text, default="[]")
    active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    __table_args__ = (UniqueConstraint("property_id", "loan_product_id", name="uq_property_financing_option"),)


class PropertyFundingAllocation(Base):
    __tablename__ = "property_funding_allocations"
    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("property_purchases.id", ondelete="RESTRICT"), index=True)
    loan_id: Mapped[int] = mapped_column(ForeignKey("loans.id", ondelete="RESTRICT"), index=True)
    disbursement_id: Mapped[int] = mapped_column(ForeignKey("disbursements.id", ondelete="RESTRICT"), unique=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(24), default="verified", index=True)
    allocated_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class PropertyPayment(Base):
    __tablename__ = "property_payments"
    id: Mapped[int] = mapped_column(primary_key=True)
    reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("property_purchases.id", ondelete="RESTRICT"), index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    payment_method: Mapped[str] = mapped_column(String(24), default="transfer")
    transaction_reference: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    evidence_url: Mapped[str] = mapped_column(String(1000), default="")
    payment_date: Mapped[str] = mapped_column(String(10), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    recorded_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    receipt_reference: Mapped[str | None] = mapped_column(String(60), unique=True, nullable=True)
    reversed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reversal_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)


class PropertyDocument(Base):
    __tablename__ = "property_documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("property_purchases.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(180))
    document_type: Mapped[str] = mapped_column(String(40), default="agreement")
    url: Mapped[str] = mapped_column(String(1000), default="")
    customer_visible: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PropertyInstalmentSchedule(Base):
    __tablename__ = "property_instalment_schedules"
    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("property_purchases.id", ondelete="CASCADE"), index=True)
    installment_number: Mapped[int] = mapped_column(Integer)
    due_date: Mapped[str] = mapped_column(String(10))
    amount: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    status: Mapped[str] = mapped_column(String(24), default="upcoming", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PropertyHandover(Base):
    __tablename__ = "property_handovers"
    id: Mapped[int] = mapped_column(primary_key=True)
    purchase_id: Mapped[int] = mapped_column(ForeignKey("property_purchases.id", ondelete="CASCADE"), unique=True, index=True)
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    checklist_json: Mapped[str] = mapped_column(Text, default="{}")
    notes: Mapped[str] = mapped_column(Text, default="")
    completed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
