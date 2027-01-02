from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str = Field(min_length=3, max_length=320)
    first_name: str
    last_name: str
    phone: str | None = None
    role: str
    is_active: bool
    must_change_password: bool
    created_at: datetime
    is_super_admin: bool = False
    permissions: list[str] = Field(default_factory=list)


class RegisterIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=12, max_length=128)
    phone: str | None = Field(default=None, max_length=32)
    terms_accepted: bool
    privacy_accepted: bool = True
    terms_version: str = Field(default="2026-01", max_length=40)
    privacy_version: str = Field(default="2026-01", max_length=40)

    @field_validator("terms_accepted")
    @classmethod
    def terms_required(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Terms and privacy acceptance is required")
        return value

    @field_validator("privacy_accepted")
    @classmethod
    def privacy_required(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Privacy policy acceptance is required")
        return value

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Enter a valid email address")
        return value


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    password: str


class ForgotPasswordIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)


class EmailProviderUpdateIn(BaseModel):
    code: str = Field(min_length=2, max_length=40)
    enabled: bool
    priority: int = Field(ge=1, le=100)
    primary: bool = False


class EmailProvidersUpdateIn(BaseModel):
    providers: list[EmailProviderUpdateIn] = Field(min_length=1, max_length=6)


class EmailTestIn(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    provider_code: str | None = Field(default=None, max_length=40)

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Enter a valid email address")
        return value


class EmailProviderOut(BaseModel):
    code: str
    name: str
    proposed_role: str
    configured: bool
    enabled: bool
    primary: bool
    priority: int
    status: str
    last_error: str | None = None
    last_success_at: datetime | None = None
    last_checked_at: datetime | None = None


class EmailProvidersOut(BaseModel):
    providers: list[EmailProviderOut]
    active_provider: str | None = None
    sandbox: bool = False


class EmailTestOut(BaseModel):
    status: str
    provider: str | None = None
    message_id: str | None = None
    error: str | None = None


class ResetPasswordIn(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=12, max_length=128)


class StaffCreateIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=12, max_length=128)
    phone: str | None = Field(default=None, max_length=32)
    role: str
    department_id: int | None = None
    job_designation: str | None = Field(default=None, max_length=120)
    branch: str | None = Field(default=None, max_length=120)


class AdministratorCreateIn(BaseModel):
    full_name: str = Field(min_length=3, max_length=160)
    phone: str = Field(min_length=7, max_length=32)
    email: str = Field(min_length=3, max_length=320)
    password: str = Field(min_length=12, max_length=128)
    role_ids: list[int] = Field(default_factory=list)
    branch: str | None = Field(default=None, max_length=120)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if "@" not in value or "." not in value.rsplit("@", 1)[-1]:
            raise ValueError("Enter a valid email address")
        return value


class AdminPasswordResetIn(BaseModel):
    password: str = Field(min_length=12, max_length=128)


class AdministratorStatusIn(BaseModel):
    status: str = Field(pattern=r"^(active|inactive|suspended)$")
    reason: str = Field(min_length=3, max_length=500)


class UserStatusIn(BaseModel):
    is_active: bool
    reason: str = Field(min_length=3, max_length=500)


class ProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    customer_reference: str | None = None
    branch: str | None = None
    registration_source: str = "LEGACY_UNKNOWN"
    created_by_admin_id: int | None = None
    updated_by_admin_id: int | None = None
    other_names: str | None = None
    date_of_birth: str | None = None
    address: str | None = None
    state: str | None = None
    local_government: str | None = None
    city: str | None = None
    nationality: str | None = None
    nin_last4: str | None = None
    identity_type: str | None = None
    identity_expiry_date: str | None = None
    gender: str | None = None
    marital_status: str | None = None
    employment_category: str | None = None
    employer: str | None = None
    state_of_employment: str | None = None
    local_government_of_employment: str | None = None
    department: str | None = None
    staff_id: str | None = None
    payroll_number: str | None = None
    job_designation: str | None = None
    salary_grade_level: str | None = None
    employment_date: str | None = None
    employment_status: str | None = None
    employer_contact: str | None = None
    business_name: str | None = None
    business_address: str | None = None
    business_duration_years: int | None = None
    gross_monthly_salary: Decimal | None = None
    net_monthly_salary: Decimal | None = None
    existing_loan_deductions: Decimal | None = None
    financial_commitments: Decimal | None = None
    other_income: Decimal | None = None
    bank_name: str | None = None
    bank_account_last4: str | None = None
    bank_account_holder_name: str | None = None
    salary_account: bool | None = None
    next_of_kin_name: str | None = None
    next_of_kin_relationship: str | None = None
    next_of_kin_phone: str | None = None
    guarantor_name: str | None = None
    guarantor_relationship: str | None = None
    guarantor_phone: str | None = None
    kyc_status: str | None = None
    onboarding_stage: int | None = None
    onboarding_status: str | None = None


class ProfileUpdateIn(BaseModel):
    other_names: str | None = Field(default=None, max_length=120)
    date_of_birth: str | None = Field(default=None, max_length=10)
    address: str | None = Field(default=None, max_length=500)
    state: str | None = Field(default=None, max_length=80)
    local_government: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    nationality: str | None = Field(default=None, max_length=80)
    nin_last4: str | None = Field(default=None, min_length=4, max_length=4, pattern=r"^\d{4}$")
    gender: str | None = Field(default=None, max_length=40)
    marital_status: str | None = Field(default=None, max_length=40)
    employment_category: str | None = Field(default=None, max_length=80)
    employer: str | None = Field(default=None, max_length=160)
    state_of_employment: str | None = Field(default=None, max_length=80)
    local_government_of_employment: str | None = Field(default=None, max_length=100)
    department: str | None = Field(default=None, max_length=120)
    staff_id: str | None = Field(default=None, max_length=80)
    payroll_number: str | None = Field(default=None, max_length=80)
    job_designation: str | None = Field(default=None, max_length=120)
    salary_grade_level: str | None = Field(default=None, max_length=40)
    employment_date: str | None = Field(default=None, max_length=10)
    employment_status: str | None = Field(default=None, max_length=60)
    employer_contact: str | None = Field(default=None, max_length=160)
    business_name: str | None = Field(default=None, max_length=160)
    business_address: str | None = Field(default=None, max_length=500)
    business_duration_years: int | None = Field(default=None, ge=0, le=100)
    gross_monthly_salary: Decimal | None = Field(default=None, ge=0)
    net_monthly_salary: Decimal | None = Field(default=None, ge=0)
    existing_loan_deductions: Decimal | None = Field(default=None, ge=0)
    financial_commitments: Decimal | None = Field(default=None, ge=0)
    other_income: Decimal | None = Field(default=None, ge=0)
    bank_name: str | None = Field(default=None, max_length=120)
    bank_account_last4: str | None = Field(default=None, min_length=4, max_length=4, pattern=r"^\d{4}$")
    bank_account_holder_name: str | None = Field(default=None, max_length=160)
    salary_account: bool = False
    next_of_kin_name: str | None = Field(default=None, max_length=160)
    next_of_kin_relationship: str | None = Field(default=None, max_length=80)
    next_of_kin_phone: str | None = Field(default=None, max_length=32)
    guarantor_name: str | None = Field(default=None, max_length=160)
    guarantor_relationship: str | None = Field(default=None, max_length=80)
    guarantor_phone: str | None = Field(default=None, max_length=32)
    onboarding_stage: int = Field(default=1, ge=1, le=7)


class OnboardingProgressOut(BaseModel):
    current_step: int
    completion_percent: int
    status: str
    correction_note: str | None = None
    submitted_at: datetime | None = None
    onboarding_status: str = "in_progress"
    completed_steps: list[dict] = Field(default_factory=list)
    incomplete_steps: list[dict] = Field(default_factory=list)
    next_required_step: int | None = None
    missing_requirements: list[str] = Field(default_factory=list)
    onboarding_submitted: bool = False
    kyc_status: str = "not_submitted"
    account_status: str = "active"
    available_actions: list[str] = Field(default_factory=list)


class OnboardingStateOut(BaseModel):
    user: dict
    progress: OnboardingProgressOut
    documents: list[dict] = Field(default_factory=list)
    next_of_kin: dict | None = None
    guarantors: list[dict] = Field(default_factory=list)
    submission: dict | None = None
    draft: dict = Field(default_factory=dict)


class PersonalStepIn(BaseModel):
    other_names: str | None = Field(default=None, max_length=120)
    date_of_birth: date
    gender: str = Field(min_length=2, max_length=40)
    marital_status: str | None = Field(default=None, max_length=40)
    nationality: str = Field(default="Nigerian", min_length=2, max_length=80)
    address: str = Field(min_length=5, max_length=500)
    state: str = Field(min_length=2, max_length=80)
    local_government: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=100)

    @field_validator("date_of_birth")
    @classmethod
    def dob_not_future_or_underage(cls, value: date) -> date:
        today = date.today()
        if value > today:
            raise ValueError("Date of birth cannot be in the future")
        if (today - value).days < 18 * 365:
            raise ValueError("Customer must be at least 18 years old")
        return value


class EmploymentStepIn(BaseModel):
    employment_category: str = Field(min_length=2, max_length=80)
    employer: str | None = Field(default=None, max_length=160)
    state_of_employment: str | None = Field(default=None, max_length=80)
    local_government_of_employment: str | None = Field(default=None, max_length=100)
    department: str | None = Field(default=None, max_length=120)
    staff_id: str | None = Field(default=None, max_length=80)
    payroll_number: str | None = Field(default=None, max_length=80)
    job_designation: str | None = Field(default=None, max_length=120)
    salary_grade_level: str | None = Field(default=None, max_length=40)
    employment_date: date | None = None
    employment_status: str = Field(min_length=2, max_length=60)
    employer_contact: str | None = Field(default=None, max_length=160)
    business_name: str | None = Field(default=None, max_length=160)
    business_address: str | None = Field(default=None, max_length=500)
    business_duration_years: int | None = Field(default=None, ge=0, le=100)

    @field_validator("employment_date")
    @classmethod
    def employment_date_not_future(cls, value: date | None) -> date | None:
        if value and value > date.today():
            raise ValueError("Employment date cannot be in the future")
        return value

    @model_validator(mode="after")
    def required_category_fields(self):
        category = self.employment_category.lower()
        if category in {"local_government", "state_government", "federal_government", "government"}:
            missing = [name for name, value in (("employer", self.employer), ("department", self.department), ("staff_id", self.staff_id)) if not value]
            if missing:
                raise ValueError(f"Required employment fields missing: {', '.join(missing)}")
        if category in {"self_employed", "business_owner"} and not (self.business_name or self.employer):
            raise ValueError("Business name is required for self-employed customers")
        return self


class FinancialStepIn(BaseModel):
    gross_monthly_salary: Decimal = Field(ge=0)
    net_monthly_salary: Decimal = Field(ge=0)
    existing_loan_deductions: Decimal = Field(default=Decimal("0"), ge=0)
    financial_commitments: Decimal = Field(default=Decimal("0"), ge=0)
    other_income: Decimal = Field(default=Decimal("0"), ge=0)
    bank_name: str = Field(min_length=2, max_length=120)
    account_number: str = Field(min_length=10, max_length=10, pattern=r"^\d{10}$")
    account_holder_name: str = Field(min_length=2, max_length=160)
    salary_account: bool = False

    @model_validator(mode="after")
    def valid_salary(self):
        if self.net_monthly_salary > self.gross_monthly_salary and self.gross_monthly_salary > 0:
            raise ValueError("Net salary cannot exceed gross salary")
        return self


class IdentityStepIn(BaseModel):
    bvn: str | None = Field(default=None, pattern=r"^\d{11}$")
    nin: str | None = Field(default=None, pattern=r"^\d{11}$")
    identity_type: str | None = Field(default=None, max_length=50)
    identity_number: str | None = Field(default=None, max_length=80)
    identity_expiry_date: date | None = None

    @field_validator("identity_expiry_date")
    @classmethod
    def expiry_valid(cls, value: date | None) -> date | None:
        if value and value < date.today():
            raise ValueError("Identity document has expired")
        return value


class NextOfKinIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    relationship: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=7, max_length=32)
    alternative_phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=320)
    address: str = Field(min_length=5, max_length=500)
    occupation: str | None = Field(default=None, max_length=120)


class GuarantorIn(NextOfKinIn):
    employer_or_business: str | None = Field(default=None, max_length=160)
    consent_accepted: bool

    @field_validator("consent_accepted")
    @classmethod
    def consent_required(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Guarantor consent is required")
        return value


class OnboardingSubmitIn(BaseModel):
    accuracy_accepted: bool
    privacy_acknowledged: bool
    verification_authorized: bool
    credit_check_authorized: bool = False
    declaration_version: str = Field(default="2026-01", max_length=40)

    @model_validator(mode="after")
    def declarations_required(self):
        if not self.accuracy_accepted or not self.privacy_acknowledged or not self.verification_authorized:
            raise ValueError("All required declarations must be accepted")
        return self


class CorrectionRequestIn(BaseModel):
    reason: str = Field(min_length=5, max_length=1000)
    requested_steps: list[int] = Field(default_factory=list)


class ReviewDecisionIn(BaseModel):
    decision: str = Field(pattern=r"^(approved|rejected|pending)$")
    reason: str = Field(min_length=3, max_length=1000)


class DraftSaveIn(BaseModel):
    step: int = Field(ge=1, le=7)
    data: dict


class StaffCustomerCreateIn(BaseModel):
    first_name: str = Field(min_length=1, max_length=80)
    last_name: str = Field(min_length=1, max_length=80)
    email: str = Field(min_length=3, max_length=320)
    phone: str = Field(min_length=7, max_length=32)
    branch: str | None = Field(default=None, max_length=120)
    employment_category: str | None = Field(default=None, max_length=80)
    customer_authorization: bool

    @field_validator("customer_authorization")
    @classmethod
    def authorization_required(cls, value: bool) -> bool:
        if not value:
            raise ValueError("Customer authorization is required")
        return value


class MeOut(UserOut):
    profile: ProfileOut | None = None


class AdminCustomerDirectoryOut(MeOut):
    onboarding: OnboardingProgressOut


class AdminCustomerUpdateIn(ProfileUpdateIn):
    first_name: str | None = Field(default=None, min_length=1, max_length=80)
    last_name: str | None = Field(default=None, min_length=1, max_length=80)
    email: str | None = Field(default=None, min_length=3, max_length=320)
    phone: str | None = Field(default=None, max_length=32)
    reason: str = Field(min_length=3, max_length=500)


class LoanProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    slug: str
    description: str
    min_amount: Decimal
    max_amount: Decimal
    annual_rate: Decimal
    term_months: int
    term_days: int | None = None
    min_term_days: int | None = None
    max_term_days: int | None = None
    min_term_months: int | None = None
    max_term_months: int | None = None
    rate_period: str = "annual"
    repayment_frequencies: list[str] = Field(default_factory=list)
    fees: list[dict[str, Any]] = Field(default_factory=list)
    repayment_frequency: str
    interest_method: str
    is_published: bool


class LoanProductConfigurationIn(BaseModel):
    category: str = Field(default="general", min_length=2, max_length=60)
    rate_period: str = Field(default="annual", pattern=r"^(daily|weekly|monthly|annual|term)$")
    min_term_months: int = Field(default=1, ge=1, le=120)
    max_term_months: int = Field(default=1, ge=1, le=120)
    repayment_frequencies: list[str] = Field(default_factory=lambda: ["monthly"], min_length=1)
    fees: list[dict[str, Any]] = Field(default_factory=list)
    penalties: list[dict[str, Any]] = Field(default_factory=list)
    eligibility: dict[str, Any] = Field(default_factory=dict)
    security: dict[str, Any] = Field(default_factory=dict)
    approval: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def valid_terms(self):
        if self.max_term_months < self.min_term_months:
            raise ValueError("Maximum term must be greater than or equal to minimum term")
        invalid = set(self.repayment_frequencies) - {"daily", "weekly", "monthly", "maturity"}
        if invalid:
            raise ValueError("Unsupported repayment frequency")
        return self


class LoanProductVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    product_id: int
    version: int
    snapshot_json: str
    changed_by_id: int | None = None
    effective_at: datetime
    created_at: datetime


class LoanProductManageOut(LoanProductOut):
    status: str
    category: str
    rate_period: str
    min_term_months: int
    max_term_months: int
    repayment_frequencies: list[str]
    fees: list[dict[str, Any]]
    penalties: list[dict[str, Any]]
    eligibility: dict[str, Any]
    security: dict[str, Any]
    approval: dict[str, Any]
    applications_count: int = 0


class LoanProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    slug: str = Field(min_length=2, max_length=120, pattern=r"^[a-z0-9-]+$")
    description: str = ""
    min_amount: Decimal = Field(gt=0)
    max_amount: Decimal = Field(gt=0)
    annual_rate: Decimal = Field(ge=0, le=100)
    term_months: int = Field(default=1, gt=0, le=120)
    term_days: int | None = Field(default=None, gt=0, le=3650)
    repayment_frequency: str = "monthly"
    interest_method: str = "flat"
    is_published: bool = False


class LoanProductManageIn(LoanProductIn):
    configuration: LoanProductConfigurationIn = Field(default_factory=LoanProductConfigurationIn)


class OfferLetterTemplateVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    template_id: int
    version: int
    content_html: str
    content_text: str
    content_hash: str
    status: str
    created_by_id: int | None = None
    created_at: datetime
    published_at: datetime | None = None
    archived_at: datetime | None = None


class OfferLetterTemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    document_type: str = "offer_letter"
    assigned_product_id: int | None = None
    assigned_product_name: str | None = None
    assigned_products: list[dict] = Field(default_factory=list)
    status: str
    created_by_id: int | None = None
    updated_by_id: int | None = None
    created_at: datetime
    updated_at: datetime
    current_version: int | None = None
    published_at: datetime | None = None
    published_by_id: int | None = None
    versions: list[OfferLetterTemplateVersionOut] = Field(default_factory=list)


class OfferLetterTemplateIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=1000)
    document_type: str = Field(default="offer_letter", pattern=r"^(offer_letter|clearance_letter|settlement_quotation|restructuring_agreement|settlement_confirmation)$")
    assigned_product_id: int | None = Field(default=None, gt=0)
    assigned_product_ids: list[int] = Field(default_factory=list)
    default_product_ids: list[int] = Field(default_factory=list)
    content_html: str = Field(min_length=1, max_length=500000)


class OfferLetterTemplateUpdateIn(OfferLetterTemplateIn):
    pass


class OfferLetterTemplatePreviewIn(BaseModel):
    content_html: str | None = Field(default=None, max_length=500000)
    product_id: int | None = Field(default=None, gt=0)


class OfferLetterTemplateAssignmentsIn(BaseModel):
    product_ids: list[int] = Field(default_factory=list)
    default_product_ids: list[int] = Field(default_factory=list)


class LoanApplicationIn(BaseModel):
    product_id: int
    purpose: str = Field(default="Loan application", min_length=2, max_length=160)
    amount: Decimal = Field(gt=0)
    term_months: int = Field(gt=0, le=120)
    term_days: int | None = Field(default=None, gt=0, le=3650)


class LoanApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reference: str
    applicant_id: int
    product_id: int
    purpose: str
    initiated_by_id: int | None = None
    assigned_to_id: int | None = None
    assigned_by_id: int | None = None
    assigned_at: datetime | None = None
    amount: Decimal
    term_months: int
    term_days: int | None = None
    default_interest_rate: Decimal | None = None
    proposed_interest_rate: Decimal | None = None
    approved_interest_rate: Decimal | None = None
    interest_adjustment_reason: str | None = None
    interest_adjustment_requested_by_id: int | None = None
    interest_adjustment_approved_by_id: int | None = None
    interest_adjustment_requested_at: datetime | None = None
    interest_adjustment_approved_at: datetime | None = None
    terms_version: int = 1
    status: str
    created_at: datetime
    updated_at: datetime


class LoanApplicantSummaryOut(BaseModel):
    id: int
    customer_reference: str | None = None
    full_name: str
    photo_url: str | None = None
    email: str
    phone: str | None = None
    account_status: str
    registration_status: str | None = None
    kyc_status: str = "pending"
    onboarding_completion: int = 0
    registration_date: datetime
    employment_category: str | None = None


class AdminLoanApplicationOut(LoanApplicationOut):
    applicant: LoanApplicantSummaryOut | None = None
    loan_product_name: str | None = None
    forwarded_by_name: str | None = None
    forwarded_at: datetime | None = None


class LoanApplicationAssignmentIn(BaseModel):
    assigned_to_id: int | None = Field(default=None, gt=0)


class LoanApplicationDraftIn(BaseModel):
    product_id: int | None = None
    data: dict[str, Any] = Field(default_factory=dict)


class LoanApplicationDraftOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_id: int
    product_id: int | None = None
    data: dict[str, Any]
    status: str
    created_at: datetime
    updated_at: datetime


class LoanApplicationCorrectionIn(BaseModel):
    reason: str = Field(min_length=3, max_length=500)
    requested_fields: list[str] = Field(default_factory=list)


class LoanApplicationStatusIn(BaseModel):
    status: str = Field(min_length=3, max_length=30)
    reason: str = Field(min_length=3, max_length=500)


class LoanApplicationStatusHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    application_id: int
    from_status: str | None = None
    to_status: str
    changed_by_id: int | None = None
    reason: str
    created_at: datetime
    actor_name: str | None = None


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    event_key: str
    title: str
    message: str
    read_at: datetime | None = None
    created_at: datetime


class DepartmentIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=500)


class DepartmentOut(DepartmentIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool
    created_at: datetime


class PermissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    name: str
    module: str


class ModuleOut(BaseModel):
    id: int
    module_key: str
    module_name: str
    description: str
    parent_module_id: int | None = None
    category: str
    icon: str
    admin_route: str | None = None
    customer_route: str | None = None
    supports_admin_portal: bool
    supports_customer_portal: bool
    admin_enabled: bool
    customer_enabled: bool
    operational_status: str
    implementation_status: str
    is_protected: bool
    display_order: int
    version: int
    updated_at: datetime
    created_at: datetime


class ModuleAvailabilityOut(BaseModel):
    module_key: str
    module_name: str
    portal: str
    available: bool
    reason: str
    operational_status: str
    implementation_status: str
    admin_route: str | None = None
    customer_route: str | None = None
    parent_module_id: int | None = None


class ModuleUpdateIn(BaseModel):
    admin_enabled: bool | None = None
    customer_enabled: bool | None = None
    operational_status: str | None = Field(default=None, pattern=r"^(enabled|restricted|disabled)$")
    reason: str = Field(min_length=3, max_length=500)
    expected_version: int | None = Field(default=None, ge=1)


class ModuleBulkUpdateIn(BaseModel):
    module_ids: list[int] = Field(min_length=1, max_length=100)
    operational_status: str = Field(pattern=r"^(enabled|restricted|disabled)$")
    reason: str = Field(min_length=3, max_length=500)


class ModuleHistoryOut(BaseModel):
    id: int
    module_id: int
    actor_id: int | None = None
    action: str
    previous_configuration: dict
    new_configuration: dict
    reason: str
    created_at: datetime


class RoleIn(BaseModel):
    code: str = Field(min_length=2, max_length=60, pattern=r"^[a-z0-9_]+$")
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=500)
    permission_ids: list[int] = Field(default_factory=list)


class RoleAssignmentIn(BaseModel):
    role_ids: list[int] = Field(default_factory=list)


class RoleOut(RoleIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool
    is_system: bool
    created_at: datetime


class StaffProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    staff_reference: str
    branch: str | None = None
    department_id: int | None = None
    job_designation: str | None = None
    other_names: str | None = None
    employment_status: str
    created_at: datetime


class StaffDetailOut(BaseModel):
    user: UserOut
    profile: StaffProfileOut | None = None
    roles: list[RoleOut] = Field(default_factory=list)


class AdministratorListOut(BaseModel):
    items: list[StaffDetailOut]
    total: int
    stats: dict[str, int]


class QuoteOut(BaseModel):
    principal: Decimal
    interest_amount: Decimal
    total_repayable: Decimal
    installment_amount: Decimal
    term_months: int
    interest_method: str


class LoanCalculatorIn(BaseModel):
    product_id: int
    amount: Decimal = Field(gt=0)
    term_months: int = Field(gt=0, le=120)
    repayment_frequency: str = Field(default="monthly", pattern=r"^(daily|weekly|monthly)$")


class ApplicationActionIn(BaseModel):
    reason: str = Field(min_length=3, max_length=500)
    offer_template_id: int | None = Field(default=None, gt=0)
    assessment_reviewed: bool = False
    override_reason: str | None = Field(default=None, min_length=3, max_length=500)


class CreditAssessmentRunIn(BaseModel):
    customer_id: int = Field(gt=0)
    application_id: int | None = Field(default=None, gt=0)
    product_id: int | None = Field(default=None, gt=0)
    mode: str = Field(default="general", pattern=r"^(general|loan_specific)$")
    proposed_amount: Decimal | None = Field(default=None, gt=0)
    proposed_interest_rate: Decimal | None = Field(default=None, ge=0, le=1000)
    proposed_term_months: int | None = Field(default=None, gt=0, le=120)
    proposed_term_days: int | None = Field(default=None, gt=0, le=3650)
    repayment_frequency: str = Field(default="monthly", pattern=r"^(daily|weekly|monthly)$")


class CreditAssessmentTemplateIn(BaseModel):
    name: str = Field(min_length=3, max_length=160)
    description: str = Field(default="", max_length=4000)
    criteria: list[dict] = Field(default_factory=list)
    risk_rules: list[dict] = Field(default_factory=list)
    assessment_information: list[dict] = Field(default_factory=list)
    supporting_documents: list[dict] = Field(default_factory=list)
    verification_requirements: list[dict] = Field(default_factory=list)
    eligibility_rules: list[dict] = Field(default_factory=list)
    precautions: list[dict] = Field(default_factory=list)
    status: str = Field(default="draft", pattern=r"^(draft|published|archived)$")


class CreditAssessmentCategoryIn(BaseModel):
    code: str = Field(min_length=2, max_length=60, pattern=r"^[a-z0-9_\-]+$")
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=4000)
    requirements: dict = Field(default_factory=dict)
    is_active: bool = True


class CreditAssessmentPolicyConfigIn(BaseModel):
    config_type: str = Field(pattern=r"^(scoring_rule|risk_classification|eligibility|risk_advisory|verification_requirement|policy)$")
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=4000)
    payload: dict = Field(default_factory=dict)
    status: str = Field(default="draft", pattern=r"^(draft|published|archived)$")


class CreditAssessmentAssignmentIn(BaseModel):
    product_ids: list[int] = Field(default_factory=list)
    category_ids: list[int] = Field(default_factory=list)
    default_product_id: int | None = Field(default=None, gt=0)


class CreditAssessmentReviewIn(BaseModel):
    decision: str = Field(min_length=2, max_length=40)
    reason: str = Field(min_length=3, max_length=1000)
    override: bool = False


class OfferAcceptanceIn(BaseModel):
    offer_version: int = Field(ge=1)
    document_sha256: str = Field(min_length=64, max_length=64, pattern=r"^[a-fA-F0-9]{64}$")
    signature_method: str = Field(pattern=r"^(typed|drawn)$")
    typed_signature: str | None = Field(default=None, max_length=160)
    signature_data: str | None = Field(default=None, max_length=700000)
    declaration_accepted: bool
    acceptance_declaration: str = Field(min_length=30, max_length=1000)

    @model_validator(mode="after")
    def signature_requirements(self):
        if not self.declaration_accepted:
            raise ValueError("You must confirm the acceptance declaration")
        if self.signature_method == "typed" and not self.typed_signature:
            raise ValueError("A typed signature is required")
        if self.signature_method == "drawn" and not self.signature_data:
            raise ValueError("A drawn signature is required")
        return self


class ApplicationInterestAdjustmentIn(BaseModel):
    proposed_rate: Decimal = Field(ge=0, le=100)
    reason: str = Field(min_length=3, max_length=500)


class OfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    application_id: int
    version: int
    offer_template_id: int | None = None
    offer_template_version: int | None = None
    principal: Decimal
    interest_amount: Decimal
    total_repayable: Decimal
    installment_amount: Decimal
    status: str
    issued_at: datetime
    expires_at: datetime | None = None
    accepted_at: datetime | None = None
    offer_reference: str | None = None
    document_available: bool = False
    document_sha256: str | None = None
    document_generated_at: datetime | None = None
    document_status: str | None = None
    document_page_count: int | None = None
    acceptance_reference: str | None = None
    acceptance_declaration: str | None = None
    acceptance_signature_method: str | None = None
    acceptance_user_name: str | None = None
    accepted_document_available: bool = False


class InstallmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    installment_number: int
    due_date: str
    principal_due: Decimal
    interest_due: Decimal
    principal_paid: Decimal
    interest_paid: Decimal
    fee_due: Decimal = Decimal("0")
    penalty_due: Decimal = Decimal("0")
    fee_paid: Decimal = Decimal("0")
    penalty_paid: Decimal = Decimal("0")
    status: str


class LoanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    reference: str
    application_id: int
    customer_id: int
    principal: Decimal
    interest_amount: Decimal
    total_repayable: Decimal
    principal_outstanding: Decimal
    interest_outstanding: Decimal
    term_months: int
    term_days: int | None = None
    repayment_frequency: str = "monthly"
    status: str
    disbursed_at: datetime
    schedule_version: int
    installments: list[InstallmentOut] = Field(default_factory=list)


class CustomerDashboardTransactionOut(BaseModel):
    date: str
    reference: str
    title: str
    counterparty: str
    category: str
    amount: Decimal
    direction: str
    status: str


class CustomerDashboardOut(BaseModel):
    user: MeOut
    onboarding: OnboardingProgressOut
    applications: list[LoanApplicationOut] = Field(default_factory=list)
    account_balance: Decimal | None = None
    total_savings: Decimal = Decimal("0")
    total_thrift: Decimal = Decimal("0")
    active_savings_plans: int = 0
    active_thrift_plans: int = 0
    loans: list[LoanOut] = Field(default_factory=list)
    transactions: list[CustomerDashboardTransactionOut] = Field(default_factory=list)
    notifications: list[dict] = Field(default_factory=list)


class RepaymentIn(BaseModel):
    amount: Decimal = Field(gt=0)
    idempotency_key: str = Field(min_length=8, max_length=80)
    payment_method: str = Field(default="cash", pattern=r"^(cash|bank_transfer|pos|agent_collection|salary_deduction|cheque|online_payment|other)$")
    payment_date: str | None = None
    transaction_reference: str | None = Field(default=None, max_length=120)
    narration: str = Field(default="", max_length=1000)
    branch: str | None = Field(default=None, max_length=120)
    collection_agent_id: int | None = Field(default=None, gt=0)

    @field_validator("payment_date")
    @classmethod
    def valid_payment_date(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return date.fromisoformat(value).isoformat()


class RepaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    loan_id: int
    reference: str
    idempotency_key: str
    amount: Decimal
    interest_allocated: Decimal
    principal_allocated: Decimal
    fee_allocated: Decimal = Decimal("0")
    penalty_allocated: Decimal = Decimal("0")
    unallocated_amount: Decimal = Decimal("0")
    payment_method: str = "cash"
    payment_date: str | None = None
    transaction_reference: str | None = None
    verification_status: str = "confirmed"
    receipt_reference: str | None = None
    verified_at: datetime | None = None
    reversed_at: datetime | None = None
    status: str
    received_at: datetime


class StatementEntryOut(BaseModel):
    date: str
    reference: str
    entry_type: str
    amount: Decimal
    principal_allocated: Decimal = Decimal("0")
    interest_allocated: Decimal = Decimal("0")


class LoanStatementOut(BaseModel):
    loan_id: int
    reference: str
    principal: Decimal
    total_repayable: Decimal
    principal_outstanding: Decimal
    interest_outstanding: Decimal
    entries: list[StatementEntryOut]


class SettlementRequestIn(BaseModel):
    loan_id: int = Field(gt=0)
    proposed_settlement_date: str = Field(min_length=10, max_length=10)
    reason: str = Field(default="", max_length=1000)


class SettlementRequestOut(BaseModel):
    id: int
    reference: str
    loan_id: int
    customer_id: int
    proposed_settlement_date: str
    status: str
    quoted_amount: Decimal | None = None
    quote_expires_at: str | None = None
    reason: str
    created_at: datetime


class SettlementSummaryOut(BaseModel):
    total_settled_loans: int = 0
    settled_today: int = 0
    settled_this_month: int = 0
    total_principal_recovered: Decimal = Decimal("0")
    total_interest_recovered: Decimal = Decimal("0")
    total_fees_recovered: Decimal = Decimal("0")
    normal_settlements: int = 0
    early_settlements: int = 0
    recovery_settlements: int = 0
    pending_closure: int = 0



class RepaymentRecordIn(BaseModel):
    loan_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0)
    payment_method: str = Field(pattern=r"^(cash|bank_transfer|pos|agent_collection|salary_deduction|cheque|online_payment|other)$")
    payment_date: str
    transaction_reference: str | None = Field(default=None, max_length=120)
    branch: str | None = Field(default=None, max_length=120)
    collection_agent_id: int | None = Field(default=None, gt=0)
    narration: str = Field(default="", max_length=1000)
    idempotency_key: str = Field(min_length=8, max_length=80)

    @field_validator("payment_date")
    @classmethod
    def valid_date(cls, value: str) -> str:
        return date.fromisoformat(value).isoformat()


class RepaymentVerificationIn(BaseModel):
    action: str = Field(pattern=r"^(confirm|reject)$")
    reason: str = Field(default="", max_length=1000)


class RepaymentReversalIn(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


class RepaymentAllocationOut(BaseModel):
    installment_id: int | None
    installment_number: int | None = None
    principal_amount: Decimal
    interest_amount: Decimal
    fee_amount: Decimal
    penalty_amount: Decimal


class RepaymentLoanSearchOut(BaseModel):
    loan_id: int
    loan_reference: str
    customer_id: int
    customer_name: str
    customer_reference: str | None = None
    product_name: str
    status: str
    principal: Decimal
    total_repayable: Decimal
    principal_outstanding: Decimal
    interest_outstanding: Decimal
    outstanding_balance: Decimal
    next_repayment_date: str | None = None
    next_repayment_amount: Decimal = Decimal("0")
    overdue_amount: Decimal = Decimal("0")


class RepaymentDashboardRowOut(RepaymentOut):
    customer_name: str
    customer_reference: str | None = None
    loan_reference: str
    product_name: str


class RecoveryActivityIn(BaseModel):
    activity_type: str = Field(default="note", min_length=2, max_length=40)
    outcome: str | None = Field(default=None, max_length=80)
    remarks: str = Field(default="", max_length=2000)
    next_follow_up_date: str | None = None

    @field_validator("next_follow_up_date")
    @classmethod
    def valid_follow_up_date(cls, value: str | None) -> str | None:
        return date.fromisoformat(value).isoformat() if value else None


class RecoveryPromiseIn(BaseModel):
    promised_amount: Decimal = Field(gt=0)
    promised_date: str
    remarks: str = Field(default="", max_length=1000)

    @field_validator("promised_date")
    @classmethod
    def valid_promised_date(cls, value: str) -> str:
        return date.fromisoformat(value).isoformat()


class RepaymentDashboardOut(BaseModel):
    expected_today: Decimal = Decimal("0")
    confirmed_today: Decimal = Decimal("0")
    shortfall_today: Decimal = Decimal("0")
    expected_week: Decimal = Decimal("0")
    expected_month: Decimal = Decimal("0")
    total_received: Decimal = Decimal("0")
    principal_outstanding: Decimal = Decimal("0")
    interest_outstanding: Decimal = Decimal("0")
    portfolio_outstanding: Decimal = Decimal("0")
    overdue_amount: Decimal = Decimal("0")
    pending_verification: int = 0
    partial_installments: int = 0
    unremitted_collections: Decimal = Decimal("0")
    repayments: list[RepaymentDashboardRowOut] = Field(default_factory=list)


class RepaymentDetailOut(BaseModel):
    loan: LoanOut
    customer: dict[str, Any]
    product: dict[str, Any]
    repayments: list[RepaymentOut] = Field(default_factory=list)
    allocations: list[RepaymentAllocationOut] = Field(default_factory=list)
    unapplied_credit: Decimal = Decimal("0")
    overdue_amount: Decimal = Decimal("0")


class InterestAdjustmentIn(BaseModel):
    proposed_rate: Decimal = Field(ge=0, le=100)
    effective_date: str = Field(min_length=10, max_length=10)
    reason: str = Field(min_length=3, max_length=500)
    idempotency_key: str = Field(min_length=8, max_length=80)

    @field_validator("effective_date")
    @classmethod
    def valid_effective_date(cls, value: str) -> str:
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError as exc:
            raise ValueError("effective_date must be an ISO date") from exc


class InterestAdjustmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    loan_id: int
    initiated_by_id: int
    approved_by_id: int | None
    idempotency_key: str
    old_interest_amount: Decimal
    new_interest_amount: Decimal
    old_outstanding_interest: Decimal
    new_outstanding_interest: Decimal
    proposed_rate: Decimal
    reason: str
    effective_date: str
    status: str
    created_at: datetime
    approved_at: datetime | None
    applied_at: datetime | None


class DisbursementIn(BaseModel):
    idempotency_key: str = Field(min_length=8, max_length=80)


class AuditEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    actor_id: int | None
    action: str
    entity_type: str
    entity_id: str | None
    outcome: str
    details: str
    created_at: datetime


class AdminCustomerDetailOut(BaseModel):
    user: MeOut
    onboarding: OnboardingProgressOut
    documents: list[CustomerDocumentOut] = Field(default_factory=list)
    next_of_kin: dict[str, Any] | None = None
    guarantors: list[dict[str, Any]] = Field(default_factory=list)
    submission: dict[str, Any] | None = None
    applications: list[LoanApplicationOut] = Field(default_factory=list)
    loans: list[LoanOut] = Field(default_factory=list)
    repayments: list[dict[str, Any]] = Field(default_factory=list)
    transactions: list[dict[str, Any]] = Field(default_factory=list)
    activity: list[AuditEventOut] = Field(default_factory=list)
    summary: dict[str, Any] = Field(default_factory=dict)
    deletion_eligibility: dict[str, Any] = Field(default_factory=dict)


class ThemeIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    light: dict[str, str] = Field(default_factory=dict)
    dark: dict[str, str] = Field(default_factory=dict)
    published: bool = True


class ThemeOut(ThemeIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    updated_at: datetime


class CustomerDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    document_type: str
    original_name: str
    mime_type: str
    size_bytes: int
    status: str
    created_at: datetime
    reviewed_by_id: int | None = None
    reviewed_at: datetime | None = None
    review_comment: str | None = None
    expires_at: datetime | None = None
    document_side: str = "single"
    submission_source: str = "LEGACY_UNKNOWN"
    captured_by_id: int | None = None
    capture_timestamp: datetime | None = None


class KycDecisionIn(BaseModel):
    status: str = Field(pattern=r"^(verified|rejected|pending)$")
    reason: str = Field(min_length=3, max_length=500)


class KycAssignIn(BaseModel):
    reviewer_id: int | None = None


class KycCheckReviewIn(BaseModel):
    status: str = Field(pattern=r"^(pending|under_review|completed|rejected|not_applicable)$")
    evidence_note: str = Field(default="", max_length=1000)


class KycInformationRequestIn(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


class KycResubmitIn(BaseModel):
    note: str = Field(default="", max_length=1000)


class KycReverifyIn(BaseModel):
    reason: str = Field(min_length=3, max_length=1000)


class KycDocumentReviewIn(BaseModel):
    status: str = Field(pattern=r"^(pending|reviewed|rejected|replacement_requested)$")
    reason: str = Field(default="", max_length=1000)
    expires_at: datetime | None = None


class KycRequirementIn(BaseModel):
    code: str = Field(min_length=2, max_length=80, pattern=r"^[a-z0-9_\-]+$")
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=1000)
    category_code: str = Field(default="all", min_length=2, max_length=80)
    requirement_type: str = Field(default="information", max_length=40)
    mandatory: bool = True
    accepted_document_types: list[str] = Field(default_factory=list)
    verification_method: str = Field(default="manual_review", max_length=50)
    status: str = Field(default="draft", pattern=r"^(draft|active|inactive|archived)$")
    applicable_product_ids: list[int] = Field(default_factory=list)
    evidence_requirements: list[str] = Field(default_factory=list)
    validity_days: int | None = Field(default=None, ge=1, le=3650)
    reverification_days: int | None = Field(default=None, ge=1, le=3650)
    effective_from: str | None = Field(default=None, max_length=10)
    effective_to: str | None = Field(default=None, max_length=10)


class KycRequirementOut(KycRequirementIn):
    model_config = ConfigDict(from_attributes=True)
    id: int
    version: int
    created_by_id: int | None = None
    updated_by_id: int | None = None
    created_at: datetime
    updated_at: datetime


class ContactSubmissionIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    email: str | None = Field(default=None, max_length=320)
    phone: str | None = Field(default=None, max_length=32)
    message: str = Field(min_length=5, max_length=2000)


class ContactSubmissionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str | None
    phone: str | None
    message: str
    status: str
    created_at: datetime


class AdminDashboardTransactionOut(BaseModel):
    date: datetime
    reference: str
    customer: str
    title: str
    amount: Decimal
    direction: str
    status: str


class DashboardOut(BaseModel):
    customers: int
    active_customers: int = 0
    inactive_customers: int = 0
    verified_customers: int = 0
    unverified_customers: int = 0
    incomplete_onboarding: int = 0
    new_customers: int = 0
    pending_kyc: int
    applications: int
    draft_applications: int = 0
    submitted_applications: int = 0
    approved_applications: int = 0
    rejected_applications: int = 0
    pending_applications: int
    published_products: int
    active_loans: int = 0
    total_disbursements: Decimal = Decimal("0")
    total_repayments: Decimal = Decimal("0")
    principal_outstanding: Decimal = Decimal("0")
    interest_outstanding: Decimal = Decimal("0")
    overdue_loans: int = 0
    defaulted_loans: int = 0
    interest_income: Decimal = Decimal("0")
    pending_approvals: int = 0
    recent_transactions: list[AdminDashboardTransactionOut] = Field(default_factory=list)


class ThriftPackageIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(default="", max_length=2000)
    thrift_type: str = Field(pattern=r"^(individual|rotational)$")
    default_amount: Decimal = Field(gt=0)
    allow_custom_amount: bool = False
    minimum_amount: Decimal | None = Field(default=None, gt=0)
    maximum_amount: Decimal | None = Field(default=None, gt=0)
    frequency: str = Field(default="monthly", pattern=r"^(daily|weekly|fortnightly|monthly)$")
    contribution_periods: int = Field(default=1, ge=1, le=120)
    participant_capacity: int | None = Field(default=None, ge=2, le=1000)
    automatic_group_creation: bool = True
    service_charge_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    grace_period_days: int = Field(default=0, ge=0, le=365)
    enrolment_mode: str = Field(default="automatic", pattern=r"^(automatic|manual|staff_only)$")
    branch: str | None = Field(default=None, max_length=120)
    registration_open: str | None = Field(default=None, max_length=10)
    registration_close: str | None = Field(default=None, max_length=10)
    rotation_start_date: str | None = Field(default=None, max_length=10)
    payment_methods: list[str] = Field(default_factory=lambda: ["cash", "transfer"])
    eligibility: dict[str, Any] = Field(default_factory=dict)
    terms: str = Field(default="", max_length=10000)

    @model_validator(mode="after")
    def validate_amount_range(self):
        minimum = self.minimum_amount or self.default_amount
        maximum = self.maximum_amount or self.default_amount
        if minimum > self.default_amount or maximum < self.default_amount or minimum > maximum:
            raise ValueError("Amount range must include the default amount")
        if self.thrift_type == "rotational" and not self.participant_capacity:
            raise ValueError("Rotational packages require a participant capacity")
        return self


class ThriftEnrolmentIn(BaseModel):
    package_id: int = Field(gt=0)
    customer_id: int | None = Field(default=None, gt=0)
    contribution_amount: Decimal | None = Field(default=None, gt=0)
    start_date: str | None = Field(default=None, max_length=10)
    group_id: int | None = Field(default=None, gt=0)
    accept_terms: bool = False
    collection_agent_id: int | None = Field(default=None, gt=0)


class ThriftContributionIn(BaseModel):
    account_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0)
    payment_date: str | None = Field(default=None, max_length=10)
    payment_method: str = Field(default="cash", pattern=r"^(cash|transfer|card|direct_debit|wallet)$")
    idempotency_key: str = Field(min_length=8, max_length=80)
    transaction_reference: str | None = Field(default=None, max_length=120)
    supporting_evidence: str | None = Field(default=None, max_length=2000)
    notes: str = Field(default="", max_length=2000)
    collection_agent_id: int | None = Field(default=None, gt=0)


class ThriftActionIn(BaseModel):
    reason: str = Field(default="", max_length=1000)



class LoanSummaryReportOut(BaseModel):
    as_of: str
    active_loans: int
    overdue_loans: int
    settled_loans: int
    principal_outstanding: Decimal
    interest_outstanding: Decimal
    total_repayments: Decimal


class PropertyIn(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    description: str = Field(default="", max_length=10000)
    category: str = Field(default="residential", pattern=r"^(residential|commercial|land|mixed_use)$")
    location: str = Field(default="", max_length=240)
    city: str = Field(default="", max_length=80)
    state: str = Field(default="", max_length=80)
    price: Decimal = Field(gt=0)
    deposit_percent: Decimal = Field(default=Decimal("20"), gt=0, le=100)
    duration_months: int = Field(default=12, gt=0, le=360)
    image_url: str = Field(default="", max_length=1000)


class PropertyApplicationIn(BaseModel):
    purchase_model: str = Field(default="instalment", pattern=r"^(cash|instalment|financing)$")
    initial_deposit: Decimal = Field(gt=0)
    notes: str = Field(default="", max_length=2000)


class PropertyPaymentIn(BaseModel):
    amount: Decimal = Field(gt=0)
    payment_method: str = Field(default="transfer", pattern=r"^(cash|transfer|card|wallet|direct_debit)$")
    transaction_reference: str | None = Field(default=None, max_length=120)
    evidence_url: str = Field(default="", max_length=1000)
    payment_date: str = Field(default="", max_length=10)
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=120)
    notes: str = Field(default="", max_length=2000)


class PropertyMediaIn(BaseModel):
    media_type: str = Field(default="image", pattern=r"^(image|video|panorama|rotation|floor_plan)$")
    category: str = Field(default="other", max_length=40)
    url: str = Field(min_length=1, max_length=1000)
    title: str = Field(default="", max_length=180)
    caption: str = Field(default="", max_length=500)
    alt_text: str = Field(default="", max_length=240)
    is_cover: bool = False
    sort_order: int = Field(default=0, ge=0)
    is_enabled: bool = True


class PropertyMediaUpdateIn(BaseModel):
    media_type: str | None = Field(default=None, pattern=r"^(image|video|panorama|rotation|floor_plan)$")
    category: str | None = Field(default=None, max_length=40)
    title: str | None = Field(default=None, max_length=180)
    caption: str | None = Field(default=None, max_length=500)
    alt_text: str | None = Field(default=None, max_length=240)
    is_cover: bool | None = None
    sort_order: int | None = Field(default=None, ge=0)
    is_enabled: bool | None = None


class PropertyFinancingOptionIn(BaseModel):
    loan_product_id: int
    minimum_deposit: Decimal = Field(default=Decimal("0"), ge=0)
    maximum_financing: Decimal | None = Field(default=None, gt=0)
    minimum_term_months: int | None = Field(default=None, gt=0, le=360)
    maximum_term_months: int | None = Field(default=None, gt=0, le=360)
    required_documents: list[str] = Field(default_factory=list, max_length=20)
    active: bool = True


class PropertyFinancingApplicationIn(BaseModel):
    loan_product_id: int
    initial_deposit: Decimal = Field(gt=0)
    term_months: int = Field(gt=0, le=360)
    notes: str = Field(default="", max_length=2000)


class PropertyDocumentIn(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    document_type: str = Field(default="agreement", max_length=40)
    url: str = Field(default="", max_length=1000)
    customer_visible: bool = False


class PropertyHandoverIn(BaseModel):
    checklist: dict[str, bool] = Field(default_factory=dict)
    notes: str = Field(default="", max_length=3000)


class PropertyActionIn(BaseModel):
    reason: str = Field(default="", max_length=1000)
