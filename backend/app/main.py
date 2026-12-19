from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import base64
import json
import re
import secrets
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session

from .config import get_settings
from .db import Base, SessionLocal, engine, get_db
from .dependencies import current_session, current_user, has_permission, require_csrf, require_roles, user_permission_codes
from .finance import build_schedule, ledger_accounts, money, post_balanced_entry, quote
from .models import AuditEvent, BankReference, ContactSubmission, CreditAssessment, CreditAssessmentCategory, CreditAssessmentPolicyConfig, CreditAssessmentReview, CreditAssessmentTemplate, CreditAssessmentTemplateAssignment, CustomerConsent, CustomerDocument, CustomerGuarantor, CustomerNextOfKin, CustomerProfile, Department, Disbursement, EmploymentCategory, InterestAdjustment, JournalEntry, JournalLine, Loan, LoanApplication, LoanApplicationCorrection, LoanApplicationDraft, LoanApplicationStatusHistory, LoanInstallment, LoanOffer, LoanOfferAcceptedDocument, LoanOfferAcceptance, LoanOfferDocument, LoanProduct, LoanProductConfiguration, LoanProductVersion, Notification, OfferLetterTemplate, OfferLetterTemplateProduct, OfferLetterTemplateVersion, OnboardingProgress, OnboardingSubmission, PasswordResetToken, Permission, ReferenceLocalGovernment, ReferenceState, Repayment, Role, RolePermission, SessionRecord, StaffProfile, ThemeSetting, User, UserRole
from .privacy import encrypt_field, lookup_digest
from .offer_letters import generate_accepted_offer_document, generate_offer_document, render_offer_template_preview
from .offer_letter_templates import ALLOWED_VARIABLES, DEFAULT_MASTER_HTML, content_hash, html_to_text, sanitize_html
from .reference_data import BANKS, EMPLOYMENT_CATEGORIES, STATE_LGAS
from .schemas import AdminCustomerDetailOut, AdminCustomerUpdateIn, AdminDashboardTransactionOut, AdminLoanApplicationOut, ApplicationActionIn, AuditEventOut, ContactSubmissionIn, ContactSubmissionOut, CorrectionRequestIn, CustomerDashboardOut, CustomerDocumentOut, DashboardOut, DepartmentIn, DepartmentOut, DisbursementIn, DraftSaveIn, EmploymentStepIn, FinancialStepIn, ForgotPasswordIn, GuarantorIn, IdentityStepIn, InstallmentOut, InterestAdjustmentIn, InterestAdjustmentOut, KycDecisionIn, LoanApplicantSummaryOut, LoanApplicationAssignmentIn, LoanApplicationCorrectionIn, LoanApplicationDraftIn, LoanApplicationDraftOut, LoanApplicationIn, LoanApplicationOut, LoanApplicationStatusHistoryOut, LoanApplicationStatusIn, LoanCalculatorIn, LoanOut, LoanProductConfigurationIn, LoanProductIn, LoanProductManageIn, LoanProductManageOut, LoanProductOut, LoanProductVersionOut, LoanStatementOut, LoanSummaryReportOut, LoginIn, MeOut, NextOfKinIn, NotificationOut, OfferAcceptanceIn, OfferOut, OfferLetterTemplateAssignmentsIn, OfferLetterTemplateIn, OfferLetterTemplateOut, OfferLetterTemplatePreviewIn, OfferLetterTemplateUpdateIn, OnboardingStateOut, OnboardingSubmitIn, PermissionOut, PersonalStepIn, ProfileUpdateIn, QuoteOut, RepaymentIn, RepaymentOut, RegisterIn, ResetPasswordIn, ReviewDecisionIn, RoleAssignmentIn, RoleIn, RoleOut, StaffCreateIn, StaffCustomerCreateIn, StaffDetailOut, StatementEntryOut, ThemeIn, ThemeOut, UserOut, UserStatusIn
from .schemas import ApplicationInterestAdjustmentIn, CreditAssessmentAssignmentIn, CreditAssessmentCategoryIn, CreditAssessmentPolicyConfigIn, CreditAssessmentReviewIn, CreditAssessmentRunIn, CreditAssessmentTemplateIn
from .security import hash_password, new_reset_token, new_session_values, token_digest, verify_password
from .credit_assessment import assessment_payload, render_credit_assessment_pdf, run_credit_assessment, seed_credit_reference_data

settings = get_settings()
failed_logins: dict[str, tuple[int, datetime]] = {}


def seed_reference_data() -> None:
    db = SessionLocal()
    try:
        states = {state.name: state for state in db.scalars(select(ReferenceState)).all()}
        for state_name, lgas in STATE_LGAS.items():
            state = states.get(state_name)
            if not state:
                state = ReferenceState(code=state_name[:3].upper(), name=state_name)
                db.add(state)
                db.flush()
                states[state_name] = state
            existing_lgas = {item.name for item in state.local_governments}
            for lga_name in lgas:
                if lga_name not in existing_lgas:
                    db.add(ReferenceLocalGovernment(state_id=state.id, name=lga_name))
        if not db.scalar(select(EmploymentCategory.id)):
            db.add_all([EmploymentCategory(code=code, name=name) for code, name in EMPLOYMENT_CATEGORIES])
        if not db.scalar(select(BankReference.id)):
            db.add_all([BankReference(code=code, name=name) for code, name in BANKS])
        db.commit()
    finally:
        db.close()


PERMISSION_SEED = (
    ("customers.view", "View customers", "customers"),
    ("customers.create", "Create customers", "customers"),
    ("customers.edit", "Edit customers", "customers"),
    ("customers.documents.review", "Review customer documents", "customers"),
    ("customers.verification.review", "Review customer verification", "customers"),
    ("customers.corrections.request", "Request customer corrections", "customers"),
    ("customers.activate", "Activate customers", "customers"),
    ("customers.suspend", "Suspend customers", "customers"),
    ("staff.view", "View staff", "staff"),
    ("staff.create", "Create staff", "staff"),
    ("staff.edit", "Edit staff", "staff"),
    ("staff.roles.assign", "Assign staff roles", "staff"),
    ("departments.manage", "Manage departments", "administration"),
    ("roles.manage", "Manage roles and permissions", "administration"),
    ("loan_products.view", "View loan products", "loan_products"),
    ("loan_products.create", "Create loan products", "loan_products"),
    ("loan_products.edit", "Edit loan products", "loan_products"),
    ("loan_products.publish", "Publish loan products", "loan_products"),
    ("loan_products.activate", "Activate loan products", "loan_products"),
    ("loan_products.deactivate", "Deactivate loan products", "loan_products"),
    ("applications.view", "View loan applications", "applications"),
    ("applications.create", "Create staff-assisted applications", "applications"),
    ("applications.review", "Review loan applications", "applications"),
    ("applications.adjust_interest", "Adjust individual application interest", "applications"),
    ("applications.forward_for_approval", "Forward applications for approval", "applications"),
    ("applications.corrections.request", "Request application corrections", "applications"),
    ("applications.request_correction", "Return applications for correction", "applications"),
    ("loan_approvals.view", "View loan approval queue", "loan_approvals"),
    ("loan_approvals.approve", "Approve loans", "loan_approvals"),
    ("loan_approvals.reject", "Reject loans", "loan_approvals"),
    ("loan_approvals.return_for_review", "Return approvals for review", "loan_approvals"),
    ("loan_offers.view", "View loan offers", "loan_offers"),
    ("loan_offers.manage_templates", "Manage offer letter templates", "loan_offers"),
    ("loan_offers.publish_templates", "Publish offer letter templates", "loan_offers"),
    ("loan_offers.withdraw", "Withdraw loan offers", "loan_offers"),
    ("loan_offers.reissue", "Reissue loan offers", "loan_offers"),
    ("loan_disbursements.view", "View loan disbursements", "loan_disbursements"),
    ("loan_disbursements.execute", "Execute loan disbursements", "loan_disbursements"),
    ("credit_assessment.view", "View credit assessment", "credit_assessment"),
    ("credit_assessment.assess", "Run credit assessments", "credit_assessment"),
    ("credit_assessment.recalculate", "Recalculate credit assessments", "credit_assessment"),
    ("credit_assessment.review", "Review credit assessments", "credit_assessment"),
    ("credit_assessment.manage", "Manage credit assessment policies", "credit_assessment"),
    ("credit_assessment.manage_categories", "Manage customer assessment categories", "credit_assessment"),
    ("credit_assessment.manage_templates", "Manage assessment templates", "credit_assessment"),
    ("credit_assessment.manage_scoring", "Manage credit scoring rules", "credit_assessment"),
    ("credit_assessment.manage_risk", "Manage risk classifications and advisories", "credit_assessment"),
    ("credit_assessment.manage_verification", "Manage verification requirements", "credit_assessment"),
    ("credit_assessment.publish", "Publish assessment policies", "credit_assessment"),
    ("credit_assessment.view_financial", "View customer financial assessment data", "credit_assessment"),
    ("credit_assessment.override", "Override credit advisory recommendations", "credit_assessment"),
    ("credit_assessment.report", "Export credit assessment reports", "credit_assessment"),
    ("active_loans.view", "View active loans", "active_loans"),
    ("interest_adjustments.view", "View interest adjustments", "interest_adjustments"),
    ("repayments.view", "View repayments", "repayments"),
    ("loan_recovery.view", "View loan recovery", "loan_recovery"),
    ("settled_loans.view", "View settled loans", "settled_loans"),
)


def seed_access_control() -> None:
    db = SessionLocal()
    try:
        permissions = {item.code: item for item in db.scalars(select(Permission)).all()}
        for code, name, module in PERMISSION_SEED:
            if code not in permissions:
                permission = Permission(code=code, name=name, module=module)
                db.add(permission)
                db.flush()
                permissions[code] = permission
        system_roles = {
            "super_admin": ("Super Administrator", "Full system administration"),
            "administrator": ("Administrator", "Operational administration"),
            "loan_officer": ("Loan Officer", "Loan application operations"),
            "credit_officer": ("Credit Officer", "Credit review preparation"),
            "compliance_officer": ("Compliance Officer", "Customer verification and compliance"),
            "approving_officer": ("Approving Officer", "Authorised approval workflow"),
            "accountant": ("Accountant", "Authorised financial operations"),
            "collection_agent": ("Collection Agent", "Assigned collection operations"),
            "recovery_officer": ("Recovery Officer", "Authorised recovery operations"),
            "management": ("Management", "Management reporting and oversight"),
        }
        roles = {item.code: item for item in db.scalars(select(Role)).all()}
        for code, (name, description) in system_roles.items():
            if code not in roles:
                role = Role(code=code, name=name, description=description, is_system=True)
                db.add(role)
                db.flush()
                roles[code] = role
        all_permissions = list(permissions.values())
        for code, role in roles.items():
            if code == "super_admin":
                allowed = all_permissions
            elif code == "administrator":
                allowed = [item for item in all_permissions if item.module in {"customers", "staff", "administration", "loan_products", "applications", "loan_approvals", "loan_offers", "loan_disbursements", "credit_assessment", "active_loans", "interest_adjustments", "repayments", "loan_recovery", "settled_loans"}]
            elif code == "management":
                allowed = [item for item in all_permissions if item.code.endswith(".view") or item.module in {"customers", "applications"}]
            elif code == "loan_officer":
                allowed = [item for item in all_permissions if item.module in {"customers", "applications", "loan_products"}]
            elif code == "credit_officer":
                allowed = [item for item in all_permissions if item.module in {"customers", "applications", "credit_assessment"}]
            elif code == "compliance_officer":
                allowed = [item for item in all_permissions if item.code in {"applications.view", "applications.review", "applications.request_correction"} or item.module == "customers"]
            elif code == "approving_officer":
                allowed = [item for item in all_permissions if item.module in {"applications", "loan_approvals", "credit_assessment"}]
            elif code == "accountant":
                allowed = [item for item in all_permissions if item.module in {"loan_disbursements", "repayments", "active_loans", "settled_loans"}]
            elif code == "recovery_officer":
                allowed = [item for item in all_permissions if item.module in {"applications", "loan_recovery", "repayments", "settled_loans"}]
            elif code == "collection_agent":
                allowed = [item for item in all_permissions if item.module in {"applications", "repayments", "loan_recovery", "settled_loans"}]
            else:
                allowed = [item for item in all_permissions if item.module == "applications"]
            current = {item.permission_id for item in db.scalars(select(RolePermission).where(RolePermission.role_id == role.id))}
            for permission in allowed:
                if permission.id not in current:
                    db.add(RolePermission(role_id=role.id, permission_id=permission.id))
        db.commit()
    finally:
        db.close()


def seed_offer_letter_templates() -> None:
    """Import the supplied blank Service Connect master once as an editable draft."""
    db = SessionLocal()
    try:
        existing = db.scalar(select(OfferLetterTemplate).where(OfferLetterTemplate.name == "Service Connect Limited — Original Offer Letter"))
        if existing:
            # Refresh only the untouched system seed. Admin-edited drafts and
            # published versions are immutable user data and must never be
            # overwritten during application startup.
            if existing.created_by_id is None and existing.updated_by_id is None and existing.status == "draft" and existing.assigned_product_id is None:
                version = db.scalar(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == existing.id).order_by(OfferLetterTemplateVersion.version.desc()))
                html = sanitize_html(DEFAULT_MASTER_HTML)
                if version and version.created_by_id is None:
                    version.content_html = html
                    version.content_text = html_to_text(html)
                    version.content_hash = content_hash(html)
                db.commit()
            return
        if db.scalar(select(OfferLetterTemplate.id)):
            return
        template = OfferLetterTemplate(
            name="Service Connect Limited — Original Offer Letter",
            description="Imported from the supplied blank Service Connect master PDF. Review and edit before assigning or publishing.",
            status="draft",
        )
        db.add(template)
        db.flush()
        html = sanitize_html(DEFAULT_MASTER_HTML)
        db.add(OfferLetterTemplateVersion(
            template_id=template.id,
            version=1,
            content_html=html,
            content_text=html_to_text(html),
            content_hash=content_hash(html),
            status="draft",
        ))
        db.commit()
    finally:
        db.close()


def normalize_phone(phone: str | None) -> str | None:
    if not phone:
        return None
    digits = "".join(character for character in phone if character.isdigit())
    if digits.startswith("234"):
        return f"+{digits}"
    if digits.startswith("0") and len(digits) == 11:
        return f"+234{digits[1:]}"
    if len(digits) == 10:
        return f"+234{digits}"
    raise HTTPException(status_code=422, detail="Enter a valid Nigerian phone number")


def new_customer_reference(db: Session) -> str:
    for _ in range(20):
        candidate = f"ATB-CUS-{secrets.randbelow(1_000_000):06d}"
        if not db.scalar(select(CustomerProfile.id).where(CustomerProfile.customer_reference == candidate)):
            return candidate
    raise HTTPException(status_code=503, detail="Unable to allocate a customer reference")


def ensure_onboarding_progress(db: Session, customer_id: int) -> OnboardingProgress:
    progress = db.scalar(select(OnboardingProgress).where(OnboardingProgress.customer_id == customer_id))
    if not progress:
        progress = OnboardingProgress(customer_id=customer_id, current_step=2)
        db.add(progress)
        db.flush()
    return progress


def calculate_completion(db: Session, user: User) -> int:
    profile = user.profile
    if not profile:
        return 0
    sections = [
        bool(user.first_name and user.last_name and user.email and user.phone),
        bool(profile.date_of_birth and profile.address and profile.state and profile.local_government and profile.city),
        bool(profile.employment_category and profile.employment_status),
        bool(profile.gross_monthly_salary is not None and profile.net_monthly_salary is not None and profile.bank_name and profile.bank_account_last4),
        bool(profile.nin_last4 or profile.bvn_lookup_hash or db.scalar(select(CustomerDocument.id).where(CustomerDocument.customer_id == user.id))),
        bool(db.scalar(select(CustomerNextOfKin.id).where(CustomerNextOfKin.customer_id == user.id))),
        bool(db.scalar(select(OnboardingSubmission.id).where(OnboardingSubmission.customer_id == user.id))),
    ]
    return int(round(sum(sections) / len(sections) * 100))


def ensure_application_assignment_columns() -> None:
    """Keep existing development databases compatible with the assignment feature.

    New installations get these columns from ``create_all``. Existing local databases
    were created before assignment existed, so add only the missing columns at startup.
    The Alembic migration remains the source of truth for deployed environments.
    """
    columns = {column["name"] for column in inspect(engine).get_columns("loan_applications")}
    missing = {
        "assigned_to_id": "INTEGER",
        "assigned_by_id": "INTEGER",
        "assigned_at": "TIMESTAMP WITH TIME ZONE",
    }
    missing = {name: sql_type for name, sql_type in missing.items() if name not in columns}
    if not missing:
        return
    with engine.begin() as connection:
        for name, sql_type in missing.items():
            if engine.dialect.name == "sqlite":
                sql_type = "DATETIME" if name == "assigned_at" else "INTEGER"
            connection.execute(text(f"ALTER TABLE loan_applications ADD COLUMN {name} {sql_type}"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.app_env == "development":
        Base.metadata.create_all(bind=engine)
        ensure_application_assignment_columns()
        seed_reference_data()
        seed_access_control()
        db = SessionLocal()
        try:
            seed_credit_reference_data(db)
            db.commit()
        finally:
            db.close()
        seed_offer_letter_templates()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Content-Type", "X-CSRF-Token"])


def audit(db: Session, actor_id: int | None, action: str, entity_type: str, entity_id: str | None = None, details: str = "") -> None:
    db.add(AuditEvent(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


def offer_payload(db: Session, offer: LoanOffer) -> dict:
    document = db.scalar(select(LoanOfferDocument).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version))
    acceptance = db.scalar(select(LoanOfferAcceptance).where(LoanOfferAcceptance.offer_id == offer.id))
    accepted_document = db.scalar(select(LoanOfferAcceptedDocument).where(LoanOfferAcceptedDocument.offer_id == offer.id))
    customer = db.get(User, acceptance.customer_id) if acceptance else None
    document_page_count = None
    if document:
        try:
            document_page_count = json.loads(document.snapshot_json).get("document", {}).get("page_count")
        except (TypeError, ValueError):
            document_page_count = None
    payload = {column.name: getattr(offer, column.name) for column in LoanOffer.__table__.columns}
    expires_at = None
    if document:
        try:
            expires_at = json.loads(document.snapshot_json).get("validity", {}).get("expires_at")
        except (TypeError, ValueError):
            expires_at = None
    display_status = offer.status
    if offer.status == "issued" and expires_at:
        try:
            expiry = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if datetime.now(timezone.utc) >= expiry:
                display_status = "expired"
        except ValueError:
            pass
    payload.update({
        "status": display_status,
        "expires_at": expires_at,
        "offer_reference": document.offer_reference if document else None,
        "document_available": bool(document),
        "document_sha256": document.sha256 if document else None,
        "document_generated_at": document.generated_at if document else None,
        "document_status": document.status if document else None,
        "document_page_count": document_page_count,
        "acceptance_reference": acceptance.acceptance_reference if acceptance else None,
        "acceptance_declaration": acceptance.acceptance_declaration if acceptance else None,
        "acceptance_signature_method": acceptance.signature_method if acceptance else None,
        "acceptance_user_name": f"{customer.first_name} {customer.last_name}" if customer else None,
        "accepted_document_available": bool(accepted_document),
    })
    return payload


def current_offer(db: Session, application_id: int, statuses: tuple[str, ...] | None = None) -> LoanOffer | None:
    query = select(LoanOffer).where(LoanOffer.application_id == application_id).order_by(LoanOffer.version.desc(), LoanOffer.id.desc())
    if statuses:
        query = query.where(LoanOffer.status.in_(statuses))
    return db.scalar(query)


def offer_document_file(db: Session, offer: LoanOffer):
    document = db.scalar(select(LoanOfferDocument).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version))
    if not document:
        raise HTTPException(status_code=404, detail="Offer document is not available")
    storage_root = Path(settings.document_storage_path).resolve()
    document_path = (storage_root / document.storage_name).resolve()
    if storage_root not in document_path.parents or not document_path.is_file():
        raise HTTPException(status_code=404, detail="Offer document file is missing")
    return document, document_path


def accepted_offer_document_file(db: Session, offer: LoanOffer):
    document = db.scalar(select(LoanOfferAcceptedDocument).where(LoanOfferAcceptedDocument.offer_id == offer.id))
    if not document:
        raise HTTPException(status_code=404, detail="Accepted offer document is not available")
    storage_root = Path(settings.document_storage_path).resolve()
    document_path = (storage_root / document.storage_name).resolve()
    if storage_root not in document_path.parents or not document_path.is_file():
        raise HTTPException(status_code=404, detail="Accepted offer document file is missing")
    return document, document_path


def normalized_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def store_signature_image(signature_data: str, acceptance_reference: str) -> str:
    match = re.fullmatch(r"data:image/png;base64,([A-Za-z0-9+/=]+)", signature_data or "")
    if not match:
        raise HTTPException(status_code=422, detail="Drawn signatures must be PNG data")
    try:
        raw = base64.b64decode(match.group(1), validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise HTTPException(status_code=422, detail="The drawn signature is invalid") from exc
    if len(raw) > 512_000 or not raw.startswith(b"\x89PNG\r\n\x1a\n"):
        raise HTTPException(status_code=422, detail="The drawn signature is invalid")
    storage_root = Path(settings.document_storage_path).resolve()
    storage_root.mkdir(parents=True, exist_ok=True)
    storage_name = f"offer-signature-{acceptance_reference}.png"
    (storage_root / storage_name).write_bytes(raw)
    return storage_name


def user_payload(db: Session, user: User) -> dict:
    payload = UserOut.model_validate(user).model_dump()
    payload["is_super_admin"] = user.is_active and user.role == "super_admin"
    payload["permissions"] = sorted(user_permission_codes(db, user))
    return payload


def issue_session(response: Response, db: Session, user: User) -> None:
    token, csrf, expires = new_session_values()
    db.add(SessionRecord(user_id=user.id, token_hash=token_digest(token), csrf_token=csrf, expires_at=expires))
    db.commit()
    response.set_cookie("atbridge_session", token, httponly=True, secure=settings.cookie_secure, samesite="lax", max_age=settings.session_ttl_hours * 3600)
    response.set_cookie("atbridge_csrf", csrf, httponly=False, secure=settings.cookie_secure, samesite="lax", max_age=settings.session_ttl_hours * 3600)


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "service": "atbridge-loan-api"}


@app.get("/api/v1/ready")
def ready(db: Session = Depends(get_db)):
    try:
        db.execute(select(1))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ready", "database": "connected"}


@app.get("/api/v1/system/status")
def system_status():
    return {"environment": settings.app_env, "otp_enabled": False, "external_integrations": "not_configured"}


@app.post("/api/v1/auth/register", response_model=MeOut, status_code=201)
def register(payload: RegisterIn, response: Response, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    phone = normalize_phone(payload.phone)
    now = datetime.now(timezone.utc)
    user = User(email=email, password_hash=hash_password(payload.password), first_name=payload.first_name.strip(), last_name=payload.last_name.strip(), phone=phone, role="customer")
    db.add(user)
    db.flush()
    user.profile = CustomerProfile(
        customer_reference=new_customer_reference(db),
        terms_version=payload.terms_version,
        privacy_version=payload.privacy_version,
        terms_accepted_at=now,
        privacy_accepted_at=now,
    )
    db.add(CustomerConsent(customer_id=user.id, consent_type="terms", version=payload.terms_version, accepted_at=now))
    db.add(CustomerConsent(customer_id=user.id, consent_type="privacy", version=payload.privacy_version, accepted_at=now))
    db.add(OnboardingProgress(customer_id=user.id, current_step=2, completion_percent=14, status="draft"))
    audit(db, user.id, "customer.registered", "user", str(user.id))
    db.commit()
    db.refresh(user)
    issue_session(response, db, user)
    return user_payload(db, user)


def login_user(payload: LoginIn, response: Response, db: Session, staff_only: bool = False):
    key = payload.email.lower()
    attempts, window_started = failed_logins.get(key, (0, datetime.now(timezone.utc)))
    if (datetime.now(timezone.utc) - window_started).total_seconds() > 900:
        attempts, window_started = 0, datetime.now(timezone.utc)
    if attempts >= 5:
        raise HTTPException(status_code=429, detail="Too many failed login attempts; try again later")
    user = db.scalar(select(User).where(User.email == key))
    if not user or not verify_password(user.password_hash, payload.password):
        failed_logins[key] = (attempts + 1, window_started)
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if staff_only and user.role == "customer":
        raise HTTPException(status_code=403, detail="Staff account required")
    failed_logins.pop(key, None)
    audit(db, user.id, "auth.login", "user", str(user.id))
    db.commit()
    issue_session(response, db, user)
    return user_payload(db, user)


@app.post("/api/v1/auth/login", response_model=MeOut)
def login(payload: LoginIn, response: Response, db: Session = Depends(get_db)):
    return login_user(payload, response, db)


@app.post("/api/v1/auth/staff/login", response_model=MeOut)
def staff_login(payload: LoginIn, response: Response, db: Session = Depends(get_db)):
    return login_user(payload, response, db, staff_only=True)


@app.post("/api/v1/auth/forgot-password", status_code=202)
def forgot_password(payload: ForgotPasswordIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email.lower(), User.is_active.is_(True)))
    if user:
        token, expires = new_reset_token()
        db.add(PasswordResetToken(user_id=user.id, token_hash=token_digest(token), expires_at=expires))
        audit(db, user.id, "auth.password_reset_requested", "user", str(user.id))
        db.commit()
    return {"message": "If an account matches, password recovery instructions will be sent."}


@app.post("/api/v1/auth/reset-password", status_code=204)
def reset_password(payload: ResetPasswordIn, db: Session = Depends(get_db)):
    record = db.scalar(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_digest(payload.token), PasswordResetToken.used_at.is_(None)))
    expiry = record.expires_at.replace(tzinfo=timezone.utc) if record and record.expires_at.tzinfo is None else (record.expires_at if record else None)
    if not record or not expiry or expiry <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired")
    user = db.get(User, record.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=400, detail="Reset link is invalid or expired")
    user.password_hash = hash_password(payload.password)
    record.used_at = datetime.now(timezone.utc)
    for session in db.scalars(select(SessionRecord).where(SessionRecord.user_id == user.id, SessionRecord.revoked_at.is_(None))):
        session.revoked_at = datetime.now(timezone.utc)
    audit(db, user.id, "auth.password_reset_completed", "user", str(user.id))
    db.commit()


@app.get("/api/v1/auth/me", response_model=MeOut)
def me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return user_payload(db, user)


@app.post("/api/v1/auth/logout", status_code=204)
def logout(response: Response, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    record, user = auth
    record.revoked_at = datetime.now(timezone.utc)
    audit(db, user.id, "auth.logout", "user", str(user.id))
    db.commit()
    response.delete_cookie("atbridge_session")
    response.delete_cookie("atbridge_csrf")


@app.get("/api/v1/customers/me", response_model=MeOut)
def customer_me(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    return user_payload(db, user)


@app.get("/api/v1/customers/me/dashboard", response_model=CustomerDashboardOut)
def customer_dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer(user)
    progress = ensure_onboarding_progress(db, user.id)
    progress.completion_percent = calculate_completion(db, user)
    applications = list(
        db.scalars(
            select(LoanApplication)
            .where(LoanApplication.applicant_id == user.id)
            .order_by(LoanApplication.created_at.desc())
        )
    )
    loans = list(
        db.scalars(
            select(Loan)
            .where(Loan.customer_id == user.id)
            .order_by(Loan.disbursed_at.desc())
        )
    )
    loan_ids = [loan.id for loan in loans]
    repayments = (
        list(
            db.scalars(
                select(Repayment)
                .where(Repayment.loan_id.in_(loan_ids))
                .order_by(Repayment.received_at.desc())
            )
        )
        if loan_ids
        else []
    )

    transactions: list[dict] = []
    for loan in loans:
        transactions.append(
            {
                "date": loan.disbursed_at.isoformat(),
                "reference": loan.reference,
                "title": "Loan disbursement",
                "counterparty": "Atbridge Loan",
                "category": "Loan",
                "amount": loan.principal,
                "direction": "credit",
                "status": "Successful",
            }
        )
    for repayment in repayments:
        transactions.append(
            {
                "date": repayment.received_at.isoformat(),
                "reference": repayment.reference,
                "title": "Loan repayment",
                "counterparty": "Atbridge Loan",
                "category": "Loan",
                "amount": repayment.amount,
                "direction": "debit",
                "status": "Successful" if repayment.status == "confirmed" else "Pending",
            }
        )
    transactions.sort(key=lambda item: item["date"], reverse=True)
    notifications = list(db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(20)))

    return {
        "user": user,
        "onboarding": {
            "current_step": progress.current_step,
            "completion_percent": progress.completion_percent,
            "status": progress.status,
            "correction_note": progress.correction_note,
            "submitted_at": progress.submitted_at,
        },
        "applications": applications,
        "account_balance": None,
        "total_savings": Decimal("0"),
        "total_thrift": Decimal("0"),
        "active_savings_plans": 0,
        "active_thrift_plans": 0,
        "loans": loans,
        "transactions": transactions[:20],
        "notifications": [{"id": str(item.id), "text": item.message, "time": item.created_at.isoformat(), "read": item.read_at is not None} for item in notifications],
    }


def require_customer(user: User) -> None:
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")


@app.get("/api/v1/customer/notifications", response_model=list[NotificationOut])
def customer_notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer(user)
    return list(db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.created_at.desc()).limit(100)))


@app.post("/api/v1/customer/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_customer_notification_read(notification_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    notification = db.get(Notification, notification_id)
    if not notification or notification.user_id != user.id:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.read_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(notification)
    return notification


def onboarding_state(db: Session, user: User) -> dict:
    require_customer(user)
    progress = ensure_onboarding_progress(db, user.id)
    progress.completion_percent = calculate_completion(db, user)
    db.commit()
    documents = [CustomerDocumentOut.model_validate(item).model_dump(mode="json") for item in db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == user.id).order_by(CustomerDocument.created_at.desc()))]
    kin = db.scalar(select(CustomerNextOfKin).where(CustomerNextOfKin.customer_id == user.id))
    guarantors = list(db.scalars(select(CustomerGuarantor).where(CustomerGuarantor.customer_id == user.id).order_by(CustomerGuarantor.id)))
    submission = db.scalar(select(OnboardingSubmission).where(OnboardingSubmission.customer_id == user.id))
    return {
        "user": MeOut.model_validate(user).model_dump(mode="json"),
        "progress": progress,
        "documents": documents,
        "next_of_kin": {"full_name": kin.full_name, "relationship": kin.relationship, "phone": kin.phone, "alternative_phone": kin.alternative_phone, "email": kin.email, "address": kin.address, "occupation": kin.occupation} if kin else None,
        "guarantors": [{"id": item.id, "full_name": item.full_name, "relationship": item.relationship, "phone": item.phone, "email": item.email, "address": item.address, "occupation": item.occupation, "employer_or_business": item.employer_or_business, "consent_accepted": item.consent_accepted, "verification_status": item.verification_status} for item in guarantors],
        "submission": {"reference": submission.reference, "status": submission.status, "submitted_at": submission.submitted_at} if submission else None,
        "draft": json.loads(progress.draft_json or "{}"),
    }


def move_onboarding_forward(db: Session, user: User, step: int) -> OnboardingProgress:
    progress = ensure_onboarding_progress(db, user.id)
    progress.current_step = max(progress.current_step, min(step + 1, 7))
    user.profile.onboarding_stage = progress.current_step
    progress.completion_percent = calculate_completion(db, user)
    return progress


@app.get("/api/v1/customer/onboarding", response_model=OnboardingStateOut)
def get_customer_onboarding(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return onboarding_state(db, user)


@app.get("/api/v1/customer/onboarding/progress")
def get_customer_onboarding_progress(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer(user)
    progress = ensure_onboarding_progress(db, user.id)
    progress.completion_percent = calculate_completion(db, user)
    db.commit()
    return {"current_step": progress.current_step, "completion_percent": progress.completion_percent, "status": progress.status, "correction_note": progress.correction_note, "submitted_at": progress.submitted_at}


@app.get("/api/v1/customer/onboarding/requirements")
def get_customer_onboarding_requirements(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer(user)
    category = user.profile.employment_category if user.profile else None
    required_documents = ["government_id", "proof_of_address"]
    if category in {"local_government", "state_government", "federal_government"}:
        required_documents.extend(["staff_id", "payslip"])
    return {"required_documents": required_documents, "optional_documents": ["employment_letter", "passport_photo", "other"], "kyc_status": user.profile.kyc_status if user.profile else "pending"}


@app.patch("/api/v1/customer/onboarding/draft")
def save_onboarding_draft(payload: DraftSaveIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    progress = ensure_onboarding_progress(db, user.id)
    draft = json.loads(progress.draft_json or "{}")
    draft[str(payload.step)] = payload.data
    progress.draft_json = json.dumps(draft)
    progress.current_step = payload.step
    user.profile.onboarding_stage = payload.step
    progress.completion_percent = calculate_completion(db, user)
    audit(db, user.id, "customer.onboarding.draft_saved", "onboarding_progress", str(progress.id), f"step={payload.step}")
    db.commit()
    return {"current_step": progress.current_step, "completion_percent": progress.completion_percent, "status": progress.status}


@app.get("/api/v1/reference/states")
def reference_states(db: Session = Depends(get_db)):
    return [{"id": item.id, "code": item.code, "name": item.name} for item in db.scalars(select(ReferenceState).order_by(ReferenceState.name))]


@app.get("/api/v1/reference/states/{state_id}/local-governments")
def reference_local_governments(state_id: str, db: Session = Depends(get_db)):
    state = db.scalar(select(ReferenceState).where((ReferenceState.id == int(state_id)) if state_id.isdigit() else func.lower(ReferenceState.name) == state_id.lower()))
    if not state:
        raise HTTPException(status_code=404, detail="State not found")
    return [{"id": item.id, "name": item.name, "state_id": state.id} for item in db.scalars(select(ReferenceLocalGovernment).where(ReferenceLocalGovernment.state_id == state.id).order_by(ReferenceLocalGovernment.name))]


@app.get("/api/v1/reference/employment-categories")
def reference_employment_categories(db: Session = Depends(get_db)):
    return [{"code": item.code, "name": item.name} for item in db.scalars(select(EmploymentCategory).where(EmploymentCategory.is_active.is_(True)).order_by(EmploymentCategory.name))]


@app.get("/api/v1/reference/banks")
def reference_banks(db: Session = Depends(get_db)):
    return [{"code": item.code, "name": item.name} for item in db.scalars(select(BankReference).where(BankReference.is_active.is_(True)).order_by(BankReference.name))]


@app.patch("/api/v1/customer/onboarding/personal", response_model=OnboardingStateOut)
def save_personal_step(payload: PersonalStepIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    state = db.scalar(select(ReferenceState).where(func.lower(ReferenceState.name) == payload.state.lower()))
    if not state or not db.scalar(select(ReferenceLocalGovernment.id).where(ReferenceLocalGovernment.state_id == state.id, func.lower(ReferenceLocalGovernment.name) == payload.local_government.lower())):
        raise HTTPException(status_code=422, detail="Local government does not belong to the selected state")
    profile = user.profile
    profile.other_names = payload.other_names.strip() if payload.other_names else None
    profile.date_of_birth = payload.date_of_birth.isoformat()
    profile.gender = payload.gender.strip()
    profile.marital_status = payload.marital_status.strip() if payload.marital_status else None
    profile.nationality = payload.nationality.strip()
    profile.address = payload.address.strip()
    profile.state = state.name
    profile.local_government = payload.local_government.strip()
    profile.city = payload.city.strip()
    move_onboarding_forward(db, user, 2)
    audit(db, user.id, "customer.onboarding.personal_saved", "customer_profile", str(profile.id))
    db.commit()
    db.refresh(user)
    return onboarding_state(db, user)


@app.patch("/api/v1/customer/onboarding/employment", response_model=OnboardingStateOut)
def save_employment_step(payload: EmploymentStepIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    category = db.scalar(select(EmploymentCategory).where(EmploymentCategory.code == payload.employment_category, EmploymentCategory.is_active.is_(True)))
    if not category:
        raise HTTPException(status_code=422, detail="Select a valid employment category")
    if payload.state_of_employment and payload.local_government_of_employment:
        state = db.scalar(select(ReferenceState).where(func.lower(ReferenceState.name) == payload.state_of_employment.lower()))
        if not state or not db.scalar(select(ReferenceLocalGovernment.id).where(ReferenceLocalGovernment.state_id == state.id, func.lower(ReferenceLocalGovernment.name) == payload.local_government_of_employment.lower())):
            raise HTTPException(status_code=422, detail="Employment local government does not belong to the selected state")
    for field_name, value in (("staff_id", payload.staff_id), ("payroll_number", payload.payroll_number)):
        if value and db.scalar(select(CustomerProfile.id).where(CustomerProfile.user_id != user.id, getattr(CustomerProfile, field_name) == value, CustomerProfile.employer == payload.employer)):
            raise HTTPException(status_code=409, detail=f"That {field_name.replace('_', ' ')} is already registered for this employer")
    profile = user.profile
    profile.employment_category = category.code
    profile.employer = payload.employer.strip() if payload.employer else None
    profile.state_of_employment = payload.state_of_employment
    profile.local_government_of_employment = payload.local_government_of_employment
    profile.department = payload.department.strip() if payload.department else None
    profile.staff_id = payload.staff_id.strip() if payload.staff_id else None
    profile.payroll_number = payload.payroll_number.strip() if payload.payroll_number else None
    profile.job_designation = payload.job_designation.strip() if payload.job_designation else None
    profile.salary_grade_level = payload.salary_grade_level.strip() if payload.salary_grade_level else None
    profile.employment_date = payload.employment_date.isoformat() if payload.employment_date else None
    profile.employment_status = payload.employment_status.strip()
    profile.employer_contact = payload.employer_contact.strip() if payload.employer_contact else None
    profile.business_name = payload.business_name.strip() if payload.business_name else None
    profile.business_address = payload.business_address.strip() if payload.business_address else None
    profile.business_duration_years = payload.business_duration_years
    move_onboarding_forward(db, user, 3)
    audit(db, user.id, "customer.onboarding.employment_saved", "customer_profile", str(profile.id))
    db.commit()
    db.refresh(user)
    return onboarding_state(db, user)


@app.patch("/api/v1/customer/onboarding/financial", response_model=OnboardingStateOut)
def save_financial_step(payload: FinancialStepIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    bank = db.scalar(select(BankReference).where(func.lower(BankReference.name) == payload.bank_name.lower(), BankReference.is_active.is_(True)))
    if not bank:
        raise HTTPException(status_code=422, detail="Select a bank from the approved bank list")
    profile = user.profile
    profile.gross_monthly_salary = payload.gross_monthly_salary
    profile.net_monthly_salary = payload.net_monthly_salary
    profile.existing_loan_deductions = payload.existing_loan_deductions
    profile.financial_commitments = payload.financial_commitments
    profile.other_income = payload.other_income
    profile.bank_name = bank.name
    profile.bank_account_last4 = payload.account_number[-4:]
    profile.bank_account_encrypted = encrypt_field(payload.account_number)
    profile.bank_account_holder_name = payload.account_holder_name.strip()
    profile.salary_account = payload.salary_account
    move_onboarding_forward(db, user, 4)
    audit(db, user.id, "customer.onboarding.financial_saved", "customer_profile", str(profile.id))
    db.commit()
    db.refresh(user)
    return onboarding_state(db, user)


@app.patch("/api/v1/customer/onboarding/identity", response_model=OnboardingStateOut)
def save_identity_step(payload: IdentityStepIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    for label, value, column in (("identity number", payload.nin, CustomerProfile.nin_lookup_hash), ("BVN", payload.bvn, CustomerProfile.bvn_lookup_hash)):
        digest = lookup_digest(value)
        if digest and db.scalar(select(CustomerProfile.id).where(CustomerProfile.user_id != user.id, column == digest)):
            raise HTTPException(status_code=409, detail=f"The supplied {label} is already associated with another account")
    profile = user.profile
    profile.nin_encrypted = encrypt_field(payload.nin)
    profile.nin_lookup_hash = lookup_digest(payload.nin)
    profile.nin_last4 = payload.nin[-4:] if payload.nin else None
    profile.bvn_encrypted = encrypt_field(payload.bvn)
    profile.bvn_lookup_hash = lookup_digest(payload.bvn)
    profile.identity_type = payload.identity_type
    profile.identity_number_encrypted = encrypt_field(payload.identity_number)
    profile.identity_expiry_date = payload.identity_expiry_date.isoformat() if payload.identity_expiry_date else None
    move_onboarding_forward(db, user, 5)
    audit(db, user.id, "customer.onboarding.identity_saved", "customer_profile", str(profile.id))
    db.commit()
    db.refresh(user)
    return onboarding_state(db, user)


@app.post("/api/v1/customer/onboarding/next-of-kin", response_model=OnboardingStateOut)
def save_next_of_kin(payload: NextOfKinIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    kin = db.scalar(select(CustomerNextOfKin).where(CustomerNextOfKin.customer_id == user.id))
    if not kin:
        kin = CustomerNextOfKin(customer_id=user.id, full_name=payload.full_name, relationship=payload.relationship, phone=normalize_phone(payload.phone) or payload.phone, address=payload.address)
        db.add(kin)
    kin.full_name = payload.full_name.strip()
    kin.relationship = payload.relationship.strip()
    kin.phone = normalize_phone(payload.phone) or payload.phone
    kin.alternative_phone = normalize_phone(payload.alternative_phone)
    kin.email = payload.email.lower().strip() if payload.email else None
    kin.address = payload.address.strip()
    kin.occupation = payload.occupation.strip() if payload.occupation else None
    move_onboarding_forward(db, user, 6)
    audit(db, user.id, "customer.onboarding.next_of_kin_saved", "customer_next_of_kin", str(kin.id or user.id))
    db.commit()
    db.refresh(user)
    return onboarding_state(db, user)


@app.post("/api/v1/customer/onboarding/guarantors", response_model=OnboardingStateOut)
def add_guarantor(payload: GuarantorIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    guarantor = CustomerGuarantor(customer_id=user.id, full_name=payload.full_name.strip(), relationship=payload.relationship.strip(), phone=normalize_phone(payload.phone) or payload.phone, email=payload.email.lower().strip() if payload.email else None, address=payload.address.strip(), occupation=payload.occupation.strip() if payload.occupation else None, employer_or_business=payload.employer_or_business.strip() if payload.employer_or_business else None, consent_accepted=payload.consent_accepted)
    db.add(guarantor)
    move_onboarding_forward(db, user, 6)
    audit(db, user.id, "customer.onboarding.guarantor_saved", "customer_guarantor", str(guarantor.id or user.id))
    db.commit()
    db.refresh(user)
    return onboarding_state(db, user)


@app.get("/api/v1/customer/onboarding/review", response_model=OnboardingStateOut)
def review_onboarding(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return onboarding_state(db, user)


@app.post("/api/v1/customer/onboarding/submit", response_model=OnboardingStateOut)
def submit_onboarding(payload: OnboardingSubmitIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    profile = user.profile
    progress = ensure_onboarding_progress(db, user.id)
    if db.scalar(select(OnboardingSubmission.id).where(OnboardingSubmission.customer_id == user.id)):
        raise HTTPException(status_code=409, detail="This registration has already been submitted")
    required = [profile.date_of_birth, profile.address, profile.state, profile.local_government, profile.city, profile.employment_category, profile.employment_status, profile.gross_monthly_salary, profile.net_monthly_salary, profile.bank_name, profile.bank_account_last4, profile.nin_last4 or profile.bvn_lookup_hash]
    if any(value in (None, "") for value in required) or not db.scalar(select(CustomerNextOfKin.id).where(CustomerNextOfKin.customer_id == user.id)):
        raise HTTPException(status_code=422, detail="Complete all mandatory onboarding sections before submitting")
    required_documents = {"government_id", "proof_of_address"}
    if profile.employment_category in {"local_government", "state_government", "federal_government"}:
        required_documents.update({"staff_id", "payslip"})
    existing_types = {item.document_type for item in db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == user.id))}
    if not required_documents.issubset(existing_types):
        missing = ", ".join(sorted(required_documents - existing_types))
        raise HTTPException(status_code=422, detail=f"Upload the required onboarding documents: {missing}")
    submission = OnboardingSubmission(customer_id=user.id, reference=f"ATB-REG-{secrets.token_hex(5).upper()}", declarations_json=json.dumps(payload.model_dump()))
    db.add(submission)
    profile.onboarding_status = "submitted"
    profile.kyc_status = "pending"
    progress.status = "submitted"
    progress.current_step = 7
    progress.completion_percent = 100
    progress.submitted_at = datetime.now(timezone.utc)
    progress.correction_note = None
    db.add(CustomerConsent(customer_id=user.id, consent_type="onboarding_declarations", version=payload.declaration_version))
    audit(db, user.id, "customer.onboarding.submitted", "onboarding_submission", submission.reference)
    db.commit()
    db.refresh(user)
    return onboarding_state(db, user)


@app.patch("/api/v1/customers/me/onboarding", response_model=MeOut)
def update_onboarding(payload: ProfileUpdateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == user.id))
    if not profile:
        profile = CustomerProfile(user_id=user.id)
        db.add(profile)
    for field, value in payload.model_dump().items():
        setattr(profile, field, value)
    progress = ensure_onboarding_progress(db, user.id)
    progress.current_step = max(progress.current_step, payload.onboarding_stage)
    progress.completion_percent = calculate_completion(db, user)
    audit(db, user.id, "customer.onboarding.updated", "customer_profile", str(profile.id))
    db.commit()
    db.refresh(user)
    return user


@app.get("/api/v1/customers/me/documents", response_model=list[CustomerDocumentOut])
def customer_documents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    return list(db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == user.id).order_by(CustomerDocument.created_at.desc())))


@app.post("/api/v1/customers/me/documents", response_model=CustomerDocumentOut, status_code=201)
def upload_customer_document(
    document_type: str = Form(..., min_length=2, max_length=60),
    file: UploadFile = File(...),
    auth=Depends(require_csrf),
    db: Session = Depends(get_db),
):
    _, user = auth
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    allowed_types = {"image/jpeg", "image/png", "application/pdf"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Only PDF, JPEG, and PNG documents are accepted")
    safe_name = Path(file.filename or "document").name
    if not safe_name or safe_name in {".", ".."}:
        raise HTTPException(status_code=422, detail="A valid filename is required")
    content = file.file.read(settings.max_document_size_bytes + 1)
    if len(content) > settings.max_document_size_bytes:
        raise HTTPException(status_code=413, detail="Document exceeds the 10 MB limit")
    signature_valid = (file.content_type == "application/pdf" and content.startswith(b"%PDF")) or (file.content_type == "image/jpeg" and content.startswith(b"\xff\xd8\xff")) or (file.content_type == "image/png" and content.startswith(b"\x89PNG\r\n\x1a\n"))
    if not signature_valid:
        raise HTTPException(status_code=415, detail="The file content does not match an accepted document type")
    storage_name = f"{secrets.token_urlsafe(24)}{Path(safe_name).suffix.lower()}"
    storage_dir = Path(settings.document_storage_path).resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    (storage_dir / storage_name).write_bytes(content)
    document = CustomerDocument(customer_id=user.id, document_type=document_type.strip(), original_name=safe_name, storage_name=storage_name, mime_type=file.content_type or "application/octet-stream", size_bytes=len(content), uploaded_by_id=user.id)
    db.add(document)
    db.flush()
    audit(db, user.id, "customer.document_uploaded", "customer_document", str(document.id), f"type={document.document_type}")
    db.commit()
    db.refresh(document)
    return document


@app.get("/api/v1/customers/me/documents/{document_id}")
def download_customer_document(document_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    document = db.get(CustomerDocument, document_id)
    if not document or (user.role == "customer" and document.customer_id != user.id):
        raise HTTPException(status_code=404, detail="Document not found")
    if user.role != "customer" and user.role not in {"super_admin", "administrator", "compliance_officer", "loan_officer", "credit_officer", "approving_officer", "management"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    storage_path = (Path(settings.document_storage_path).resolve() / document.storage_name).resolve()
    if storage_path.parent != Path(settings.document_storage_path).resolve() or not storage_path.is_file():
        raise HTTPException(status_code=404, detail="Document content is unavailable")
    audit(db, user.id, "customer.document_accessed", "customer_document", str(document.id), f"type={document.document_type}")
    db.commit()
    return FileResponse(storage_path, media_type=document.mime_type, filename=document.original_name)


@app.delete("/api/v1/customers/me/documents/{document_id}", status_code=204)
def delete_customer_document(document_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    document = db.get(CustomerDocument, document_id)
    if not document or document.customer_id != user.id:
        raise HTTPException(status_code=404, detail="Document not found")
    progress = ensure_onboarding_progress(db, user.id)
    if progress.status not in {"draft", "correction_required"}:
        raise HTTPException(status_code=409, detail="Submitted documents cannot be deleted")
    storage_path = Path(settings.document_storage_path).resolve() / document.storage_name
    if storage_path.is_file():
        storage_path.unlink()
    audit(db, user.id, "customer.document_deleted", "customer_document", str(document.id))
    db.delete(document)
    db.commit()


@app.get("/api/v1/loan-products", response_model=list[LoanProductOut])
def public_products(db: Session = Depends(get_db)):
    products = list(db.scalars(select(LoanProduct).order_by(LoanProduct.name)))
    visible: list[dict] = []
    for product in products:
        if customer_available_product(db, product.id):
            visible.append(managed_product_payload(db, product))
    return visible


@app.get("/api/v1/public/loan-products", response_model=list[LoanProductOut])
def public_products_alias(db: Session = Depends(get_db)):
    return public_products(db)


@app.get("/api/v1/public/loan-products/{product_id}", response_model=LoanProductOut)
def public_product_detail(product_id: int, db: Session = Depends(get_db)):
    product = customer_available_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product unavailable")
    return managed_product_payload(db, product)


@app.post("/api/v1/public/loan-calculator", response_model=QuoteOut)
def public_loan_calculator(payload: LoanCalculatorIn, db: Session = Depends(get_db)):
    product = customer_available_product(db, payload.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product unavailable")
    configuration = product_configuration(db, product.id)
    if payload.amount < product.min_amount or payload.amount > product.max_amount:
        raise HTTPException(status_code=422, detail="Amount is outside product limits")
    min_term = configuration.min_term_months if configuration else product.term_months
    max_term = configuration.max_term_months if configuration else product.term_months
    if payload.term_months < min_term or payload.term_months > max_term:
        raise HTTPException(status_code=422, detail="Term is outside product limits")
    if configuration and payload.repayment_frequency not in json.loads(configuration.repayment_frequencies_json):
        raise HTTPException(status_code=422, detail="Repayment frequency is not available for this product")
    try:
        return quote(payload.amount, product.annual_rate, payload.term_months, product.interest_method)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/v1/contact-submissions", response_model=ContactSubmissionOut, status_code=201)
def create_contact_submission(payload: ContactSubmissionIn, db: Session = Depends(get_db)):
    submission = ContactSubmission(name=payload.name.strip(), email=payload.email.lower().strip() if payload.email else None, phone=payload.phone.strip() if payload.phone else None, message=payload.message.strip())
    db.add(submission)
    db.flush()
    audit(db, None, "contact.submitted", "contact_submission", str(submission.id))
    db.commit()
    db.refresh(submission)
    return submission


@app.get("/api/v1/admin/contact-submissions", response_model=list[ContactSubmissionOut])
def admin_contact_submissions(_: User = Depends(require_roles("super_admin", "administrator", "management")), db: Session = Depends(get_db)):
    return list(db.scalars(select(ContactSubmission).order_by(ContactSubmission.created_at.desc()).limit(200)))


@app.get("/api/v1/loan-products/{product_id}/quote", response_model=QuoteOut)
def product_quote(product_id: int, amount: Decimal, term_months: int, db: Session = Depends(get_db)):
    product = customer_available_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product unavailable")
    if amount < product.min_amount or amount > product.max_amount or term_months != product.term_months:
        raise HTTPException(status_code=422, detail="Amount or term is outside product limits")
    try:
        return quote(amount, product.annual_rate, product.term_months, product.interest_method)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/v1/admin/loan-products", response_model=list[LoanProductOut])
def admin_products(user: User = Depends(require_roles("super_admin", "administrator")), db: Session = Depends(get_db)):
    return list(db.scalars(select(LoanProduct).order_by(LoanProduct.name)))


STAFF_ROLES = {"super_admin", "administrator", "loan_officer", "credit_officer", "compliance_officer", "approving_officer", "accountant", "collection_agent", "recovery_officer", "management"}
APPLICATION_ASSIGNEE_ROLES = {"super_admin", "administrator", "loan_officer", "credit_officer", "approving_officer"}
APPLICATION_APPROVAL_ROLES = {"super_admin", "administrator", "approving_officer"}
APPLICATION_ASSIGNMENT_MANAGERS = {"super_admin", "administrator"}
DEVELOPMENT_TEST_ACCOUNT_PREFIXES = (
    "access-admin-",
    "admin-dashboard-",
    "customer-actions-admin-",
    "product-admin-",
    "officer-",
    "approver-",
    "accountant-",
)


def is_development_test_account(user: User) -> bool:
    local_part, _, domain = user.email.partition("@")
    return settings.app_env == "development" and user.role in {"super_admin", "administrator"} and domain.lower() == "example.com" and local_part.lower().startswith(DEVELOPMENT_TEST_ACCOUNT_PREFIXES)


@app.get("/api/v1/admin/users", response_model=list[UserOut])
def admin_users(_: User = Depends(require_roles("super_admin", "administrator")), db: Session = Depends(get_db)):
    return list(db.scalars(select(User).where(User.role != "customer").order_by(User.created_at.desc())))


@app.post("/api/v1/admin/users", response_model=UserOut, status_code=201)
def create_staff(payload: StaffCreateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator")(actor)
    if payload.role not in STAFF_ROLES:
        raise HTTPException(status_code=422, detail="Unsupported staff role")
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    staff = User(email=email, password_hash=hash_password(payload.password), first_name=payload.first_name.strip(), last_name=payload.last_name.strip(), phone=payload.phone, role=payload.role, must_change_password=True)
    db.add(staff)
    db.flush()
    staff_profile = StaffProfile(user_id=staff.id, staff_reference=f"ATB-STF-{secrets.randbelow(1_000_000):06d}", department_id=payload.department_id, job_designation=payload.job_designation)
    db.add(staff_profile)
    role = db.scalar(select(Role).where(Role.code == payload.role))
    if role:
        db.add(UserRole(user_id=staff.id, role_id=role.id, assigned_by_id=actor.id))
    audit(db, actor.id, "staff.created", "user", str(staff.id), f"role={payload.role}")
    db.commit()
    db.refresh(staff)
    return staff


def role_payload(db: Session, role: Role) -> dict:
    permission_ids = [item.permission_id for item in db.scalars(select(RolePermission).where(RolePermission.role_id == role.id))]
    return {"id": role.id, "code": role.code, "name": role.name, "description": role.description, "permission_ids": permission_ids, "is_active": role.is_active, "is_system": role.is_system, "created_at": role.created_at}


@app.get("/api/v1/admin/staff", response_model=list[StaffDetailOut])
def list_staff(user: User = Depends(require_roles("super_admin", "administrator", "management")), db: Session = Depends(get_db)):
    staff = list(db.scalars(select(User).where(User.role != "customer").order_by(User.created_at.desc())))
    output = []
    for item in staff:
        profile = db.scalar(select(StaffProfile).where(StaffProfile.user_id == item.id))
        role_ids = [assignment.role_id for assignment in db.scalars(select(UserRole).where(UserRole.user_id == item.id))]
        roles = [db.get(Role, role_id) for role_id in role_ids]
        output.append({"user": item, "profile": profile, "roles": [role_payload(db, role) for role in roles if role]})
    return output


@app.patch("/api/v1/admin/staff/{staff_id}/roles", response_model=StaffDetailOut)
def assign_staff_roles(staff_id: int, payload: RoleAssignmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator")(actor)
    target = db.get(User, staff_id)
    if not target or target.role == "customer":
        raise HTTPException(status_code=404, detail="Staff account not found")
    if actor.role != "super_admin" and any((db.get(Role, role_id) and db.get(Role, role_id).code == "super_admin") for role_id in payload.role_ids):
        raise HTTPException(status_code=403, detail="Only a Super Administrator can assign that role")
    db.query(UserRole).filter(UserRole.user_id == target.id).delete(synchronize_session=False)
    for role_id in set(payload.role_ids):
        if not db.get(Role, role_id):
            raise HTTPException(status_code=404, detail="Role not found")
        db.add(UserRole(user_id=target.id, role_id=role_id, assigned_by_id=actor.id))
    audit(db, actor.id, "staff.roles_assigned", "user", str(target.id))
    db.commit()
    profile = db.scalar(select(StaffProfile).where(StaffProfile.user_id == target.id))
    roles = [db.get(Role, assignment.role_id) for assignment in db.scalars(select(UserRole).where(UserRole.user_id == target.id))]
    return {"user": target, "profile": profile, "roles": [role_payload(db, role) for role in roles if role]}


@app.get("/api/v1/admin/departments", response_model=list[DepartmentOut])
def list_departments(user: User = Depends(require_roles("super_admin", "administrator", "management")), db: Session = Depends(get_db)):
    return list(db.scalars(select(Department).order_by(Department.name)))


@app.post("/api/v1/admin/departments", response_model=DepartmentOut, status_code=201)
def create_department(payload: DepartmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator")(actor)
    if db.scalar(select(Department).where(func.lower(Department.name) == payload.name.lower().strip())):
        raise HTTPException(status_code=409, detail="Department already exists")
    department = Department(name=payload.name.strip(), description=payload.description.strip())
    db.add(department)
    audit(db, actor.id, "department.created", "department", str(department.id))
    db.commit()
    db.refresh(department)
    return department


@app.patch("/api/v1/admin/departments/{department_id}", response_model=DepartmentOut)
def update_department(department_id: int, payload: DepartmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator")(actor)
    department = db.get(Department, department_id)
    if not department:
        raise HTTPException(status_code=404, detail="Department not found")
    department.name = payload.name.strip()
    department.description = payload.description.strip()
    audit(db, actor.id, "department.updated", "department", str(department.id))
    db.commit()
    db.refresh(department)
    return department


@app.get("/api/v1/admin/permissions", response_model=list[PermissionOut])
def list_permissions(user: User = Depends(require_roles("super_admin", "administrator")), db: Session = Depends(get_db)):
    return list(db.scalars(select(Permission).order_by(Permission.module, Permission.name)))


@app.get("/api/v1/admin/roles", response_model=list[RoleOut])
def list_roles(user: User = Depends(require_roles("super_admin", "administrator")), db: Session = Depends(get_db)):
    return [role_payload(db, role) for role in db.scalars(select(Role).order_by(Role.name))]


@app.post("/api/v1/admin/roles", response_model=RoleOut, status_code=201)
def create_role(payload: RoleIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin")(actor)
    if db.scalar(select(Role).where(Role.code == payload.code)):
        raise HTTPException(status_code=409, detail="Role code already exists")
    role = Role(code=payload.code, name=payload.name, description=payload.description)
    db.add(role)
    db.flush()
    for permission_id in set(payload.permission_ids):
        if not db.get(Permission, permission_id):
            raise HTTPException(status_code=404, detail="Permission not found")
        db.add(RolePermission(role_id=role.id, permission_id=permission_id))
    audit(db, actor.id, "role.created", "role", str(role.id))
    db.commit()
    db.refresh(role)
    return role_payload(db, role)


@app.put("/api/v1/admin/roles/{role_id}/permissions", response_model=RoleOut)
def update_role_permissions(role_id: int, payload: RoleIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin")(actor)
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    db.query(RolePermission).filter(RolePermission.role_id == role.id).delete(synchronize_session=False)
    for permission_id in set(payload.permission_ids):
        if not db.get(Permission, permission_id):
            raise HTTPException(status_code=404, detail="Permission not found")
        db.add(RolePermission(role_id=role.id, permission_id=permission_id))
    audit(db, actor.id, "role.permissions_updated", "role", str(role.id))
    db.commit()
    db.refresh(role)
    return role_payload(db, role)


@app.patch("/api/v1/admin/users/{user_id}/status", response_model=UserOut)
def update_user_status(user_id: int, payload: UserStatusIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator")(actor)
    target = db.get(User, user_id)
    if not target or target.role == "customer":
        raise HTTPException(status_code=404, detail="Staff account not found")
    if target.id == actor.id and not payload.is_active:
        raise HTTPException(status_code=409, detail="You cannot deactivate your own account")
    target.is_active = payload.is_active
    audit(db, actor.id, "staff.status_changed", "user", str(target.id), f"active={payload.is_active}; {payload.reason}")
    db.commit()
    db.refresh(target)
    return target


@app.get("/api/v1/admin/customers", response_model=list[MeOut])
def admin_customers(_: User = Depends(require_roles("super_admin", "administrator", "compliance_officer", "loan_officer", "credit_officer", "approving_officer", "management")), db: Session = Depends(get_db)):
    return list(db.scalars(select(User).where(User.role == "customer").order_by(User.created_at.desc())))


def customer_dependencies(db: Session, customer_id: int) -> dict:
    applications = int(db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.applicant_id == customer_id)) or 0)
    loans = int(db.scalar(select(func.count(Loan.id)).where(Loan.customer_id == customer_id)) or 0)
    loan_ids = select(Loan.id).where(Loan.customer_id == customer_id)
    repayments = int(db.scalar(select(func.count(Repayment.id)).where(Repayment.loan_id.in_(loan_ids))) or 0)
    disbursements = int(db.scalar(select(func.count(Disbursement.id)).where(Disbursement.loan_id.in_(loan_ids))) or 0)
    journal_lines = int(db.scalar(select(func.count(JournalLine.id)).where(JournalLine.loan_id.in_(loan_ids))) or 0)
    outstanding = db.scalar(
        select(func.coalesce(func.sum(Loan.principal_outstanding + Loan.interest_outstanding), 0))
        .where(Loan.customer_id == customer_id)
    ) or Decimal("0")
    return {
        "applications": applications,
        "loans": loans,
        "repayments": repayments,
        "disbursements": disbursements,
        "journal_lines": journal_lines,
        "outstanding_balance": outstanding,
        "archive_allowed": True,
        "permanent_deletion_allowed": False,
        "reason": "Financial and audit records are preserved; customer removal is implemented as a reversible archive.",
    }


def admin_customer_detail(db: Session, customer: User) -> dict:
    state = onboarding_state(db, customer)
    loans = list(db.scalars(select(Loan).where(Loan.customer_id == customer.id).order_by(Loan.disbursed_at.desc())))
    applications = list(db.scalars(select(LoanApplication).where(LoanApplication.applicant_id == customer.id).order_by(LoanApplication.created_at.desc())))
    loan_ids = [loan.id for loan in loans]
    repayments = list(db.scalars(select(Repayment).where(Repayment.loan_id.in_(loan_ids)).order_by(Repayment.received_at.desc()))) if loan_ids else []
    disbursements = list(db.scalars(select(Disbursement).where(Disbursement.loan_id.in_(loan_ids)).order_by(Disbursement.confirmed_at.desc()))) if loan_ids else []
    activity = list(db.scalars(
        select(AuditEvent)
        .where(AuditEvent.entity_id.in_([str(customer.id), str(customer.profile.id) if customer.profile else ""]))
        .order_by(AuditEvent.created_at.desc())
        .limit(100)
    ))
    transactions = [
        {
            "date": item.confirmed_at,
            "reference": item.reference,
            "type": "Loan disbursement",
            "loan_reference": next((loan.reference for loan in loans if loan.id == item.loan_id), None),
            "amount": item.amount,
            "status": item.status,
        }
        for item in disbursements
    ] + [
        {
            "date": item.received_at,
            "reference": item.reference,
            "type": "Loan repayment",
            "loan_reference": next((loan.reference for loan in loans if loan.id == item.loan_id), None),
            "amount": item.amount,
            "status": item.status,
        }
        for item in repayments
    ]
    transactions.sort(key=lambda item: item["date"], reverse=True)
    dependencies = customer_dependencies(db, customer.id)
    total_repaid = sum((item.amount for item in repayments), Decimal("0"))
    active_loans = sum(1 for loan in loans if loan.status in {"active", "overdue", "defaulted"})
    return {
        "user": state["user"],
        "onboarding": state["progress"],
        "documents": state["documents"],
        "next_of_kin": state["next_of_kin"],
        "guarantors": state["guarantors"],
        "submission": state["submission"],
        "applications": applications,
        "loans": loans,
        "repayments": [
            {"id": item.id, "loan_id": item.loan_id, "reference": item.reference, "amount": item.amount, "status": item.status, "received_at": item.received_at}
            for item in repayments
        ],
        "transactions": transactions,
        "activity": activity,
        "summary": {
            "active_loans": active_loans,
            "outstanding_balance": dependencies["outstanding_balance"],
            "total_repaid": total_repaid,
            "profile_completion": state["progress"].completion_percent,
            "kyc_status": customer.profile.kyc_status if customer.profile else "pending",
        },
        "deletion_eligibility": dependencies,
    }


@app.get("/api/v1/admin/customers/{customer_id}", response_model=AdminCustomerDetailOut)
def get_admin_customer(customer_id: int, auth_user: User = Depends(require_roles("super_admin", "administrator", "compliance_officer", "loan_officer", "credit_officer", "approving_officer", "management")), db: Session = Depends(get_db)):
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    audit(db, auth_user.id, "customer.viewed", "user", str(customer.id), "admin customer detail accessed")
    db.commit()
    return admin_customer_detail(db, customer)


@app.patch("/api/v1/admin/customers/{customer_id}", response_model=MeOut)
def update_admin_customer(customer_id: int, payload: AdminCustomerUpdateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator", "loan_officer")(actor)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    if payload.email is not None:
        email = payload.email.strip().lower()
        conflict = db.scalar(select(User).where(User.email == email, User.id != customer.id))
        if conflict:
            raise HTTPException(status_code=409, detail="Another account already uses that email")
        customer.email = email
    if payload.phone is not None:
        phone = normalize_phone(payload.phone)
        conflict = db.scalar(select(User).where(User.phone == phone, User.id != customer.id))
        if conflict:
            raise HTTPException(status_code=409, detail="Another account already uses that phone number")
        customer.phone = phone
    if payload.first_name is not None:
        customer.first_name = payload.first_name.strip()
    if payload.last_name is not None:
        customer.last_name = payload.last_name.strip()
    profile = customer.profile or CustomerProfile(user_id=customer.id)
    if customer.profile is None:
        db.add(profile)
        db.flush()
    profile_changes = payload.model_dump(exclude_unset=True)
    profile_changes.pop("first_name", None)
    profile_changes.pop("last_name", None)
    profile_changes.pop("email", None)
    profile_changes.pop("phone", None)
    reason = profile_changes.pop("reason", "")
    sensitive_fields = {"nin_last4", "employment_category", "employer", "bank_name", "bank_account_last4", "bank_account_holder_name", "gross_monthly_salary", "net_monthly_salary"}
    for field, value in profile_changes.items():
        if hasattr(profile, field):
            setattr(profile, field, value)
    if sensitive_fields.intersection(profile_changes):
        profile.kyc_status = "pending"
    audit(db, actor.id, "customer.updated", "user", str(customer.id), f"reason={reason}; fields={','.join(sorted(profile_changes))}")
    db.commit()
    db.refresh(customer)
    return customer


def set_customer_status(db: Session, actor: User, customer: User, is_active: bool, reason: str, archived: bool = False) -> User:
    customer.is_active = is_active
    profile = customer.profile or CustomerProfile(user_id=customer.id)
    if customer.profile is None:
        db.add(profile)
        db.flush()
    profile.onboarding_status = "archived" if archived else ("suspended" if not is_active else "active")
    if not is_active:
        for session in db.scalars(select(SessionRecord).where(SessionRecord.user_id == customer.id, SessionRecord.revoked_at.is_(None))):
            session.revoked_at = datetime.now(timezone.utc)
    audit(db, actor.id, "customer.archived" if archived else ("customer.suspended" if not is_active else "customer.activated"), "user", str(customer.id), reason)
    db.commit()
    db.refresh(customer)
    return customer


@app.post("/api/v1/admin/customers/{customer_id}/suspend", response_model=MeOut)
def suspend_admin_customer(customer_id: int, payload: UserStatusIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator", "management")(actor)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    return set_customer_status(db, actor, customer, False, payload.reason)


@app.post("/api/v1/admin/customers/{customer_id}/activate", response_model=MeOut)
def activate_admin_customer(customer_id: int, payload: UserStatusIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator", "management")(actor)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    return set_customer_status(db, actor, customer, True, payload.reason)


@app.delete("/api/v1/admin/customers/{customer_id}", response_model=MeOut)
def archive_admin_customer(customer_id: int, payload: UserStatusIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator")(actor)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    return set_customer_status(db, actor, customer, False, payload.reason, archived=True)


@app.post("/api/v1/admin/customers/{customer_id}/restore", response_model=MeOut)
def restore_admin_customer(customer_id: int, payload: UserStatusIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator")(actor)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    return set_customer_status(db, actor, customer, True, payload.reason)


@app.post("/api/v1/admin/customers", response_model=MeOut, status_code=201)
def create_staff_customer(payload: StaffCustomerCreateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator", "loan_officer")(actor)
    email = payload.email.strip().lower()
    phone = normalize_phone(payload.phone)
    if db.scalar(select(User.id).where(User.email == email)) or db.scalar(select(User.id).where(User.phone == phone)):
        raise HTTPException(status_code=409, detail="A customer with those contact details already exists")
    temporary_password = secrets.token_urlsafe(32)
    customer = User(email=email, password_hash=hash_password(temporary_password), first_name=payload.first_name.strip(), last_name=payload.last_name.strip(), phone=phone, role="customer", must_change_password=True)
    db.add(customer)
    db.flush()
    customer.profile = CustomerProfile(customer_reference=new_customer_reference(db), terms_version="staff-assisted-2026-01", privacy_version="2026-01", terms_accepted_at=datetime.now(timezone.utc), privacy_accepted_at=datetime.now(timezone.utc))
    db.add(OnboardingProgress(customer_id=customer.id, current_step=2, completion_percent=14, status="draft"))
    db.add(CustomerConsent(customer_id=customer.id, consent_type="staff_customer_authorization", version="2026-01"))
    audit(db, actor.id, "staff.customer_created", "user", str(customer.id), "customer_authorization=true; password_delivery=not_configured")
    db.commit()
    db.refresh(customer)
    return customer


@app.get("/api/v1/admin/customers/{customer_id}/onboarding", response_model=OnboardingStateOut)
def admin_customer_onboarding(customer_id: int, _: User = Depends(require_roles("super_admin", "administrator", "compliance_officer", "loan_officer", "credit_officer", "management")), db: Session = Depends(get_db)):
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    return onboarding_state(db, customer)


@app.post("/api/v1/admin/customers/{customer_id}/request-correction", response_model=OnboardingStateOut)
def request_customer_correction(customer_id: int, payload: CorrectionRequestIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator", "compliance_officer", "loan_officer", "credit_officer")(actor)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    progress = ensure_onboarding_progress(db, customer.id)
    progress.status = "correction_required"
    progress.correction_note = payload.reason
    progress.current_step = min(payload.requested_steps or [progress.current_step], key=lambda step: step if step >= 1 else 99)
    customer.profile.onboarding_status = "correction_required"
    audit(db, actor.id, "customer.onboarding.correction_requested", "user", str(customer.id), payload.reason)
    db.commit()
    db.refresh(customer)
    return onboarding_state(db, customer)


@app.post("/api/v1/admin/customers/{customer_id}/review", response_model=OnboardingStateOut)
def review_customer_onboarding(customer_id: int, payload: ReviewDecisionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator", "compliance_officer", "management")(actor)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    progress = ensure_onboarding_progress(db, customer.id)
    progress.status = "under_review" if payload.decision == "pending" else "reviewed"
    customer.profile.onboarding_status = progress.status
    if payload.decision == "rejected":
        customer.profile.onboarding_status = "rejected"
    progress.correction_note = payload.reason if payload.decision == "rejected" else None
    progress.submitted_at = progress.submitted_at
    audit(db, actor.id, f"customer.onboarding.review_{payload.decision}", "user", str(customer.id), payload.reason)
    db.commit()
    db.refresh(customer)
    return onboarding_state(db, customer)


@app.post("/api/v1/admin/customers/{customer_id}/kyc", response_model=MeOut)
def decide_customer_kyc(customer_id: int, payload: KycDecisionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator", "compliance_officer")(actor)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == customer.id))
    if not profile:
        profile = CustomerProfile(user_id=customer.id)
        db.add(profile)
        db.flush()
    profile.kyc_status = payload.status
    audit(db, actor.id, "customer.kyc_status_changed", "customer_profile", str(profile.id), f"status={payload.status}; {payload.reason}")
    db.commit()
    db.refresh(customer)
    return customer


def product_configuration(db: Session, product_id: int) -> LoanProductConfiguration | None:
    return db.scalar(select(LoanProductConfiguration).where(LoanProductConfiguration.product_id == product_id))


def customer_available_product(db: Session, product_id: int) -> LoanProduct | None:
    """Return a product customers can select.

    Lifecycle configuration is authoritative for products created or edited
    through the admin portal. Older products without a configuration continue
    to use the legacy is_published flag.
    """
    product = db.get(LoanProduct, product_id)
    if not product:
        return None
    configuration = product_configuration(db, product.id)
    if configuration:
        return product if configuration.status == "active" else None
    return product if product.is_published else None


def managed_product_payload(db: Session, product: LoanProduct) -> dict:
    configuration = product_configuration(db, product.id)
    if not configuration:
        return {**LoanProductOut.model_validate(product).model_dump(), "status": "active" if product.is_published else "draft", "category": "general", "rate_period": "annual", "min_term_months": product.term_months, "max_term_months": product.term_months, "repayment_frequencies": [product.repayment_frequency], "fees": [], "penalties": [], "eligibility": {}, "security": {}, "approval": {}, "applications_count": int(db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.product_id == product.id)) or 0)}
    effective_published = product.is_published or configuration.status in {"published", "active"}
    effective_term_months = product.term_months if configuration.min_term_months <= product.term_months <= configuration.max_term_months else configuration.min_term_months
    return {
        **LoanProductOut.model_validate(product).model_dump(),
        "is_published": effective_published,
        "term_months": effective_term_months,
        "status": configuration.status,
        "category": configuration.category,
        "rate_period": configuration.rate_period,
        "min_term_months": configuration.min_term_months,
        "max_term_months": configuration.max_term_months,
        "repayment_frequencies": json.loads(configuration.repayment_frequencies_json),
        "fees": json.loads(configuration.fees_json),
        "penalties": json.loads(configuration.penalties_json),
        "eligibility": json.loads(configuration.eligibility_json),
        "security": json.loads(configuration.security_json),
        "approval": json.loads(configuration.approval_json),
        "applications_count": int(db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.product_id == product.id)) or 0),
    }


def record_product_version(db: Session, product: LoanProduct, actor_id: int | None) -> LoanProductVersion:
    latest = db.scalar(select(func.max(LoanProductVersion.version)).where(LoanProductVersion.product_id == product.id)) or 0
    snapshot = managed_product_payload(db, product)
    version = LoanProductVersion(product_id=product.id, version=int(latest) + 1, snapshot_json=json.dumps(snapshot, default=str), changed_by_id=actor_id)
    db.add(version)
    db.flush()
    return version


def apply_product_configuration(configuration: LoanProductConfiguration, payload: LoanProductConfigurationIn, actor_id: int | None) -> None:
    configuration.category = payload.category.strip()
    configuration.rate_period = payload.rate_period
    configuration.min_term_months = payload.min_term_months
    configuration.max_term_months = payload.max_term_months
    configuration.repayment_frequencies_json = json.dumps(payload.repayment_frequencies)
    configuration.fees_json = json.dumps(payload.fees)
    configuration.penalties_json = json.dumps(payload.penalties)
    configuration.eligibility_json = json.dumps(payload.eligibility)
    configuration.security_json = json.dumps(payload.security)
    configuration.approval_json = json.dumps(payload.approval)
    configuration.updated_by_id = actor_id


@app.get("/api/v1/admin/loan-products/manage", response_model=list[LoanProductManageOut])
def admin_managed_products(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "loan_products.view", "applications.view", "loan_approvals.view", any_permission=True)
    return [managed_product_payload(db, product) for product in db.scalars(select(LoanProduct).order_by(LoanProduct.name))]


@app.post("/api/v1/admin/loan-products", response_model=LoanProductManageOut, status_code=201)
def create_product(payload: LoanProductManageIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    if payload.max_amount < payload.min_amount:
        raise HTTPException(status_code=422, detail="Maximum amount must be greater than minimum amount")
    if payload.term_days is not None and payload.term_days < 1:
        raise HTTPException(status_code=422, detail="Loan duration must be at least one day")
    if db.scalar(select(LoanProduct).where(LoanProduct.slug == payload.slug)):
        raise HTTPException(status_code=409, detail="Product slug already exists")
    product_data = payload.model_dump(exclude={"configuration"})
    product = LoanProduct(**product_data)
    product.min_term_days = payload.configuration.eligibility.get("min_duration_days")
    product.max_term_days = payload.configuration.eligibility.get("max_duration_days")
    db.add(product)
    db.flush()
    configuration = LoanProductConfiguration(product_id=product.id, status="active" if payload.is_published else "draft", min_term_months=payload.configuration.min_term_months, max_term_months=payload.configuration.max_term_months)
    apply_product_configuration(configuration, payload.configuration, user.id)
    db.add(configuration)
    db.flush()
    record_product_version(db, product, user.id)
    audit(db, user.id, "loan_product.created", "loan_product", str(product.id))
    db.commit()
    db.refresh(product)
    return managed_product_payload(db, product)


@app.get("/api/v1/admin/loan-products/{product_id}", response_model=LoanProductManageOut)
def admin_product_detail(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "loan_products.view", "applications.view", "loan_approvals.view", any_permission=True)
    product = db.get(LoanProduct, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product not found")
    return managed_product_payload(db, product)


@app.patch("/api/v1/admin/loan-products/{product_id}", response_model=LoanProductManageOut)
def update_product(product_id: int, payload: LoanProductManageIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    product = db.get(LoanProduct, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product not found")
    if payload.max_amount < payload.min_amount:
        raise HTTPException(status_code=422, detail="Maximum amount must be greater than minimum amount")
    if payload.term_days is not None and payload.term_days < 1:
        raise HTTPException(status_code=422, detail="Loan duration must be at least one day")
    duplicate = db.scalar(select(LoanProduct).where(LoanProduct.slug == payload.slug, LoanProduct.id != product_id))
    if duplicate:
        raise HTTPException(status_code=409, detail="Product slug already exists")
    previous_status = product_configuration(db, product_id)
    product.name = payload.name.strip()
    product.slug = payload.slug
    product.description = payload.description
    product.min_amount = payload.min_amount
    product.max_amount = payload.max_amount
    product.annual_rate = payload.annual_rate
    product.term_months = payload.term_months
    product.term_days = payload.term_days
    product.min_term_days = payload.configuration.eligibility.get("min_duration_days")
    product.max_term_days = payload.configuration.eligibility.get("max_duration_days")
    product.repayment_frequency = payload.repayment_frequency
    product.interest_method = payload.interest_method
    # Editing a product must not silently remove customer availability from an
    # already published/active lifecycle configuration. Status changes belong
    # to the explicit publish/activate/deactivate actions.
    product.is_published = payload.is_published or (previous_status is not None and previous_status.status in {"published", "active"})
    configuration = previous_status or LoanProductConfiguration(product_id=product.id)
    if previous_status is None:
        db.add(configuration)
    apply_product_configuration(configuration, payload.configuration, user.id)
    db.flush()
    record_product_version(db, product, user.id)
    audit(db, user.id, "loan_product.updated", "loan_product", str(product.id))
    db.commit()
    db.refresh(product)
    return managed_product_payload(db, product)


def change_product_status(product_id: int, status_value: str, actor: User, db: Session) -> dict:
    product = db.get(LoanProduct, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product not found")
    configuration = product_configuration(db, product_id) or LoanProductConfiguration(product_id=product_id)
    if configuration.id is None:
        db.add(configuration)
    current_status = configuration.status
    if status_value == current_status:
        raise HTTPException(status_code=409, detail=f"Product is already {current_status}")
    allowed_transitions = {
        "draft": {"published", "archived"},
        "published": {"active", "archived"},
        "active": {"inactive"},
        "inactive": {"active", "archived"},
        "archived": set(),
    }
    if status_value != current_status and status_value not in allowed_transitions.get(current_status, set()):
        raise HTTPException(status_code=409, detail=f"Cannot change a {current_status} product to {status_value}")
    if status_value == "active":
        if product.min_amount <= 0 or product.max_amount < product.min_amount or product.term_months < 1 or product.annual_rate < 0:
            raise HTTPException(status_code=422, detail="Complete valid loan terms before activating this product")
        if configuration.min_term_months < 1 or configuration.max_term_months < configuration.min_term_months:
            raise HTTPException(status_code=422, detail="Complete valid repayment duration before activating this product")
        if product.term_days is not None and product.term_days < 1:
            raise HTTPException(status_code=422, detail="Complete a valid loan duration in days before activating this product")
        if configuration.rate_period not in {"monthly", "annual", "term"}:
            raise HTTPException(status_code=422, detail="Select an approved interest rate period before activating this product")
        if not json.loads(configuration.repayment_frequencies_json or "[]"):
            raise HTTPException(status_code=422, detail="Select at least one repayment frequency before activating this product")
    configuration.status = status_value
    product.is_published = status_value in {"published", "active"}
    db.flush()
    record_product_version(db, product, actor.id)
    audit(db, actor.id, f"loan_product.{status_value}", "loan_product", str(product.id))
    db.commit()
    db.refresh(product)
    return managed_product_payload(db, product)


@app.post("/api/v1/admin/loan-products/{product_id}/publish", response_model=LoanProductManageOut)
def publish_product(product_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    return change_product_status(product_id, "published", user, db)


@app.post("/api/v1/admin/loan-products/{product_id}/activate", response_model=LoanProductManageOut)
def activate_product(product_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    return change_product_status(product_id, "active", user, db)


@app.post("/api/v1/admin/loan-products/{product_id}/deactivate", response_model=LoanProductManageOut)
def deactivate_product(product_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    return change_product_status(product_id, "inactive", user, db)


@app.post("/api/v1/admin/loan-products/{product_id}/archive", response_model=LoanProductManageOut)
def archive_product(product_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    return change_product_status(product_id, "archived", user, db)


@app.get("/api/v1/admin/loan-products/{product_id}/versions", response_model=list[LoanProductVersionOut])
def product_versions(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "loan_products.view", "applications.view", "loan_approvals.view", any_permission=True)
    if not db.get(LoanProduct, product_id):
        raise HTTPException(status_code=404, detail="Loan product not found")
    return list(db.scalars(select(LoanProductVersion).where(LoanProductVersion.product_id == product_id).order_by(LoanProductVersion.version.desc())))


@app.get("/api/v1/admin/loan-products/{product_id}/applications", response_model=list[AdminLoanApplicationOut])
def product_applications(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "applications.view", "loan_approvals.view", any_permission=True)
    if not db.get(LoanProduct, product_id):
        raise HTTPException(status_code=404, detail="Loan product not found")
    applications = list(db.scalars(select(LoanApplication).where(LoanApplication.product_id == product_id).order_by(LoanApplication.created_at.desc())))
    return admin_application_payloads(db, applications)


def offer_template_payload(db: Session, template: OfferLetterTemplate) -> dict:
    assignments = list(db.scalars(select(OfferLetterTemplateProduct).where(OfferLetterTemplateProduct.template_id == template.id).order_by(OfferLetterTemplateProduct.product_id)))
    assigned_products = []
    for assignment in assignments:
        product = db.get(LoanProduct, assignment.product_id)
        if product:
            assigned_products.append({"id": product.id, "name": product.name, "is_default": assignment.is_default})
    # Keep the legacy one-product fields populated for older clients and old rows.
    if not assigned_products and template.assigned_product_id:
        product = db.get(LoanProduct, template.assigned_product_id)
        if product:
            assigned_products.append({"id": product.id, "name": product.name, "is_default": True})
    product = db.get(LoanProduct, template.assigned_product_id) if template.assigned_product_id else None
    versions = list(db.scalars(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id).order_by(OfferLetterTemplateVersion.version.desc())))
    current = next((item for item in versions if item.status == "published"), versions[0] if versions else None)
    published = next((item for item in versions if item.status == "published"), None)
    payload = {
        "id": template.id,
        "name": template.name,
        "description": template.description,
        "assigned_product_id": template.assigned_product_id,
        "assigned_product_name": product.name if product else None,
        "assigned_products": assigned_products,
        "status": template.status,
        "created_by_id": template.created_by_id,
        "updated_by_id": template.updated_by_id,
        "created_at": template.created_at,
        "updated_at": template.updated_at,
        "current_version": current.version if current else None,
        "published_at": published.published_at if published else None,
        "published_by_id": published.created_by_id if published else None,
        "versions": versions,
    }
    return payload


def _normalise_assignment_ids(payload: OfferLetterTemplateIn | OfferLetterTemplateAssignmentsIn) -> list[int]:
    ids = list(getattr(payload, "product_ids", []) or [])
    if hasattr(payload, "assigned_product_ids"):
        ids.extend(getattr(payload, "assigned_product_ids", []) or [])
        legacy_id = getattr(payload, "assigned_product_id", None)
        if legacy_id:
            ids.append(legacy_id)
    return sorted(set(ids))


def _set_template_assignments(db: Session, template: OfferLetterTemplate, product_ids: list[int], default_product_ids: list[int], actor_id: int) -> None:
    product_ids = sorted(set(product_ids))
    default_product_ids = sorted(set(default_product_ids).intersection(product_ids))
    if not product_ids:
        db.query(OfferLetterTemplateProduct).filter(OfferLetterTemplateProduct.template_id == template.id).delete(synchronize_session=False)
        template.assigned_product_id = None
        return
    missing = set(product_ids) - {row.product_id for row in db.scalars(select(OfferLetterTemplateProduct).where(OfferLetterTemplateProduct.template_id == template.id))}
    if missing:
        db.add_all([OfferLetterTemplateProduct(template_id=template.id, product_id=product_id, is_default=False, assigned_by_id=actor_id) for product_id in missing])
        db.flush()
    db.query(OfferLetterTemplateProduct).filter(OfferLetterTemplateProduct.template_id == template.id, OfferLetterTemplateProduct.product_id.not_in(product_ids)).delete(synchronize_session=False)
    rows = list(db.scalars(select(OfferLetterTemplateProduct).where(OfferLetterTemplateProduct.template_id == template.id)))
    for row in rows:
        row.is_default = row.product_id in default_product_ids
        row.assigned_by_id = actor_id
    # There can be only one default per product; clear any other template default
    # whenever this template is explicitly made the default.
    for product_id in default_product_ids:
        db.query(OfferLetterTemplateProduct).filter(OfferLetterTemplateProduct.product_id == product_id, OfferLetterTemplateProduct.template_id != template.id).update({OfferLetterTemplateProduct.is_default: False}, synchronize_session=False)
    template.assigned_product_id = product_ids[0]


def eligible_offer_templates(db: Session, product_id: int) -> list[tuple[OfferLetterTemplate, OfferLetterTemplateVersion, bool]]:
    templates = db.scalars(select(OfferLetterTemplate).where(OfferLetterTemplate.status == "published").order_by(OfferLetterTemplate.name)).all()
    result: list[tuple[OfferLetterTemplate, OfferLetterTemplateVersion, bool]] = []
    for template in templates:
        assignment = db.scalar(select(OfferLetterTemplateProduct).where(OfferLetterTemplateProduct.template_id == template.id, OfferLetterTemplateProduct.product_id == product_id))
        legacy_match = template.assigned_product_id == product_id and assignment is None
        if not assignment and not legacy_match:
            continue
        version = db.scalar(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id, OfferLetterTemplateVersion.status == "published").order_by(OfferLetterTemplateVersion.version.desc()))
        if version:
            result.append((template, version, bool(assignment.is_default) if assignment else True))
    return result


def automatic_offer_template(db: Session, product_id: int) -> tuple[OfferLetterTemplate, OfferLetterTemplateVersion, bool] | None:
    """Resolve the one template that should be used for a new offer.

    A product may have several published templates for historical or operational
    choice, but issuing a contract must never depend on a staff member manually
    picking one. The product default is authoritative; when there is only one
    eligible template it is safe to use it automatically.
    """
    eligible = eligible_offer_templates(db, product_id)
    defaults = [item for item in eligible if item[2]]
    if len(defaults) > 1:
        raise HTTPException(status_code=409, detail="This loan product has more than one default offer-letter template. Keep one default before approving a loan.")
    if defaults:
        return defaults[0]
    if len(eligible) == 1:
        return eligible[0]
    return None


def offer_template_access(db: Session, user: User, write: bool = False) -> None:
    ensure_permission(db, user, "loan_offers.manage_templates" if write else "loan_offers.view", "loan_offers.manage_templates", any_permission=True)


@app.get("/api/v1/admin/offers")
def admin_generated_offers(status_filter: str | None = None, search: str | None = None, skip: int = 0, limit: int = 25, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "loan_offers.view")
    limit = min(max(limit, 1), 100)
    query = select(LoanOffer).order_by(LoanOffer.issued_at.desc(), LoanOffer.version.desc())
    if status_filter and status_filter != "expired":
        query = query.where(LoanOffer.status == status_filter)
    offers = list(db.scalars(query.offset(max(skip, 0)).limit(limit)))
    rows = []
    for offer in offers:
        application = db.get(LoanApplication, offer.application_id)
        customer = db.get(User, application.applicant_id) if application else None
        product = db.get(LoanProduct, application.product_id) if application else None
        item = offer_payload(db, offer)
        item.update({"customer_name": f"{customer.first_name} {customer.last_name}" if customer else "Unknown customer", "customer_id": customer.id if customer else None, "application_reference": application.reference if application else None, "product_name": product.name if product else "Unknown product"})
        if status_filter and item["status"] != status_filter:
            continue
        if search and search.casefold() not in " ".join(str(item.get(key) or "") for key in ("offer_reference", "customer_name", "application_reference", "product_name")).casefold():
            continue
        rows.append(item)
    return rows


@app.get("/api/v1/admin/offers/{offer_id}")
def admin_generated_offer_detail(offer_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "loan_offers.view")
    offer = db.get(LoanOffer, offer_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    application = db.get(LoanApplication, offer.application_id)
    customer = db.get(User, application.applicant_id) if application else None
    product = db.get(LoanProduct, application.product_id) if application else None
    item = offer_payload(db, offer)
    item.update({"customer_name": f"{customer.first_name} {customer.last_name}" if customer else "Unknown customer", "customer_id": customer.id if customer else None, "application_reference": application.reference if application else None, "product_name": product.name if product else "Unknown product"})
    return item


@app.post("/api/v1/admin/offers/{offer_id}/withdraw", response_model=OfferOut)
def withdraw_generated_offer(offer_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "loan_offers.withdraw")
    offer = db.get(LoanOffer, offer_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    if offer.status in {"accepted", "disbursed"}:
        raise HTTPException(status_code=409, detail="Accepted or disbursed offers require an authorised amendment process")
    if offer.status != "issued":
        raise HTTPException(status_code=409, detail="Only an issued offer can be withdrawn")
    offer.status = "withdrawn"
    application = db.get(LoanApplication, offer.application_id)
    if application and application.status == "approved":
        application.status = "offer_withdrawn"
    audit(db, user.id, "loan_offer.withdrawn", "loan_offer", str(offer.id), payload.reason)
    db.commit()
    db.refresh(offer)
    return offer_payload(db, offer)


@app.post("/api/v1/admin/offers/{offer_id}/reissue", response_model=OfferOut)
def reissue_generated_offer(offer_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "loan_offers.reissue")
    previous = db.get(LoanOffer, offer_id)
    if not previous:
        raise HTTPException(status_code=404, detail="Offer not found")
    if previous.status in {"accepted", "disbursed"}:
        raise HTTPException(status_code=409, detail="Accepted or disbursed offers cannot be reissued without an authorised amendment process")
    application = db.get(LoanApplication, previous.application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Loan application not found")
    selected = automatic_offer_template(db, application.product_id)
    if not selected:
        raise HTTPException(status_code=409, detail="No published offer-letter template is assigned to this loan product")
    selected_template, selected_version, _ = selected
    previous.status = "superseded"
    new_offer = LoanOffer(application_id=application.id, version=previous.version + 1, offer_template_id=selected_template.id, offer_template_version=selected_version.version, principal=previous.principal, interest_amount=previous.interest_amount, total_repayable=previous.total_repayable, installment_amount=previous.installment_amount, status="issued")
    db.add(new_offer)
    db.flush()
    generate_offer_document(db, application, new_offer, settings, user.id)
    application.status = "approved"
    audit(db, user.id, "loan_offer.reissued", "loan_offer", str(new_offer.id), f"previous_offer_id={previous.id};reason={payload.reason}")
    db.commit()
    db.refresh(new_offer)
    return offer_payload(db, new_offer)


@app.get("/api/v1/admin/offer-letter-templates", response_model=list[OfferLetterTemplateOut])
def admin_offer_letter_templates(user: User = Depends(current_user), db: Session = Depends(get_db)):
    offer_template_access(db, user)
    templates = db.scalars(select(OfferLetterTemplate).order_by(OfferLetterTemplate.updated_at.desc(), OfferLetterTemplate.name)).all()
    return [offer_template_payload(db, template) for template in templates]


@app.get("/api/v1/admin/offer-letter-templates/{template_id}", response_model=OfferLetterTemplateOut)
def admin_offer_letter_template(template_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    offer_template_access(db, user)
    template = db.get(OfferLetterTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Offer-letter template not found")
    return offer_template_payload(db, template)


def _create_template_version(db: Session, template: OfferLetterTemplate, content_html: str, actor_id: int, version: int | None = None) -> OfferLetterTemplateVersion:
    safe_html = sanitize_html(content_html)
    if not safe_html:
        raise HTTPException(status_code=422, detail="Template content cannot be empty")
    variables = set(re.findall(r"\{\{\s*([a-z_]+)\s*\}\}", safe_html))
    unknown = sorted(variables - set(ALLOWED_VARIABLES))
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unsupported template variable(s): {', '.join(unknown)}")
    latest = db.scalar(select(func.max(OfferLetterTemplateVersion.version)).where(OfferLetterTemplateVersion.template_id == template.id)) or 0
    item = OfferLetterTemplateVersion(
        template_id=template.id,
        version=version or int(latest) + 1,
        content_html=safe_html,
        content_text=html_to_text(safe_html),
        content_hash=content_hash(safe_html),
        status="draft",
        created_by_id=actor_id,
    )
    db.add(item)
    db.flush()
    return item


@app.post("/api/v1/admin/offer-letter-templates", response_model=OfferLetterTemplateOut, status_code=201)
def create_offer_letter_template(payload: OfferLetterTemplateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    offer_template_access(db, user, write=True)
    product_ids = _normalise_assignment_ids(payload)
    if any(not db.get(LoanProduct, product_id) for product_id in product_ids):
        raise HTTPException(status_code=404, detail="One or more assigned loan products were not found")
    template = OfferLetterTemplate(name=payload.name.strip(), description=payload.description.strip(), status="draft", created_by_id=user.id, updated_by_id=user.id)
    db.add(template)
    db.flush()
    _set_template_assignments(db, template, product_ids, payload.default_product_ids, user.id)
    _create_template_version(db, template, payload.content_html, user.id, 1)
    audit(db, user.id, "offer_letter_template.created", "offer_letter_template", str(template.id))
    db.commit()
    db.refresh(template)
    return offer_template_payload(db, template)


@app.patch("/api/v1/admin/offer-letter-templates/{template_id}", response_model=OfferLetterTemplateOut)
def update_offer_letter_template(template_id: int, payload: OfferLetterTemplateUpdateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    offer_template_access(db, user, write=True)
    template = db.get(OfferLetterTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Offer-letter template not found")
    product_ids = _normalise_assignment_ids(payload)
    if any(not db.get(LoanProduct, product_id) for product_id in product_ids):
        raise HTTPException(status_code=404, detail="One or more assigned loan products were not found")
    template.name = payload.name.strip()
    template.description = payload.description.strip()
    template.updated_by_id = user.id
    _set_template_assignments(db, template, product_ids, payload.default_product_ids, user.id)
    # Editing a published template creates a new draft version while the last
    # published version remains available for new offers until explicitly replaced.
    if template.status != "published":
        template.status = "draft"
    _create_template_version(db, template, payload.content_html, user.id)
    audit(db, user.id, "offer_letter_template.updated", "offer_letter_template", str(template.id))
    db.commit()
    db.refresh(template)
    return offer_template_payload(db, template)


@app.post("/api/v1/admin/offer-letter-templates/{template_id}/duplicate", response_model=OfferLetterTemplateOut, status_code=201)
def duplicate_offer_letter_template(template_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    offer_template_access(db, user, write=True)
    source = db.get(OfferLetterTemplate, template_id)
    if not source:
        raise HTTPException(status_code=404, detail="Offer-letter template not found")
    version = db.scalar(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == source.id).order_by(OfferLetterTemplateVersion.version.desc()))
    if not version:
        raise HTTPException(status_code=409, detail="Template has no editable version")
    copy = OfferLetterTemplate(name=f"{source.name} (Copy)", description=source.description, status="draft", created_by_id=user.id, updated_by_id=user.id)
    db.add(copy)
    db.flush()
    source_assignments = list(db.scalars(select(OfferLetterTemplateProduct).where(OfferLetterTemplateProduct.template_id == source.id)))
    _set_template_assignments(db, copy, [item.product_id for item in source_assignments], [item.product_id for item in source_assignments if item.is_default], user.id)
    _create_template_version(db, copy, version.content_html, user.id, 1)
    audit(db, user.id, "offer_letter_template.duplicated", "offer_letter_template", str(copy.id), f"source={source.id}")
    db.commit()
    db.refresh(copy)
    return offer_template_payload(db, copy)


@app.post("/api/v1/admin/offer-letter-templates/{template_id}/publish", response_model=OfferLetterTemplateOut)
def publish_offer_letter_template(template_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "loan_offers.publish_templates")
    template = db.get(OfferLetterTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Offer-letter template not found")
    if not db.scalar(select(OfferLetterTemplateProduct.id).where(OfferLetterTemplateProduct.template_id == template.id)) and not template.assigned_product_id:
        raise HTTPException(status_code=422, detail="Assign this template to a loan product before publishing")
    version = db.scalar(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id, OfferLetterTemplateVersion.status == "draft").order_by(OfferLetterTemplateVersion.version.desc()))
    if not version:
        raise HTTPException(status_code=409, detail="There is no draft version to publish")
    # Publishing is independent per template. It never archives another
    # template assigned to the same product.
    for old in db.scalars(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id, OfferLetterTemplateVersion.status == "published")):
        old.status = "archived"
        old.archived_at = datetime.now(timezone.utc)
    version.status = "published"
    version.published_at = datetime.now(timezone.utc)
    template.status = "published"
    template.updated_by_id = user.id
    audit(db, user.id, "offer_letter_template.published", "offer_letter_template", str(template.id), f"version={version.version};product={template.assigned_product_id}")
    db.commit()
    db.refresh(template)
    return offer_template_payload(db, template)


@app.patch("/api/v1/admin/offer-letter-templates/{template_id}/assignments", response_model=OfferLetterTemplateOut)
def update_offer_letter_template_assignments(template_id: int, payload: OfferLetterTemplateAssignmentsIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    offer_template_access(db, user, write=True)
    template = db.get(OfferLetterTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Offer-letter template not found")
    if any(not db.get(LoanProduct, product_id) for product_id in payload.product_ids):
        raise HTTPException(status_code=404, detail="One or more assigned loan products were not found")
    _set_template_assignments(db, template, payload.product_ids, payload.default_product_ids, user.id)
    template.updated_by_id = user.id
    audit(db, user.id, "offer_letter_template.assignments_updated", "offer_letter_template", str(template.id), f"products={payload.product_ids};defaults={payload.default_product_ids}")
    db.commit()
    db.refresh(template)
    return offer_template_payload(db, template)


@app.post("/api/v1/admin/offer-letter-templates/{template_id}/archive", response_model=OfferLetterTemplateOut)
def archive_offer_letter_template(template_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    offer_template_access(db, user, write=True)
    template = db.get(OfferLetterTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Offer-letter template not found")
    template.status = "archived"
    template.updated_by_id = user.id
    for version in db.scalars(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id, OfferLetterTemplateVersion.status == "published")):
        version.status = "archived"
        version.archived_at = datetime.now(timezone.utc)
    audit(db, user.id, "offer_letter_template.archived", "offer_letter_template", str(template.id))
    db.commit()
    db.refresh(template)
    return offer_template_payload(db, template)


@app.post("/api/v1/admin/offer-letter-templates/{template_id}/preview")
def preview_offer_letter_template(template_id: int, payload: OfferLetterTemplatePreviewIn | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    offer_template_access(db, user)
    template = db.get(OfferLetterTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Offer-letter template not found")
    version = db.scalar(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id).order_by(OfferLetterTemplateVersion.version.desc()))
    content = payload.content_html if payload and payload.content_html is not None else (version.content_html if version else "")
    if not content.strip():
        raise HTTPException(status_code=422, detail="Template content cannot be empty")
    return Response(content=render_offer_template_preview(content, settings, template.name), media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="offer-template-{template.id}.pdf"'})


@app.post("/api/v1/loan-applications", response_model=LoanApplicationOut, status_code=201)
def create_application(payload: LoanApplicationIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    product = customer_available_product(db, payload.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product unavailable")
    if payload.amount < product.min_amount or payload.amount > product.max_amount:
        raise HTTPException(status_code=422, detail="Amount is outside product limits")
    configuration = product_configuration(db, product.id)
    min_term_months = configuration.min_term_months if configuration else product.term_months
    max_term_months = configuration.max_term_months if configuration else product.term_months
    if product.term_days is not None and payload.term_days is not None:
        if payload.term_days < (product.min_term_days or product.term_days) or payload.term_days > (product.max_term_days or product.term_days):
            raise HTTPException(status_code=422, detail="Loan duration is outside product limits")
    elif payload.term_months < min_term_months or payload.term_months > max_term_months:
        raise HTTPException(status_code=422, detail="Term must match the published product term")
    reference = f"ATB-LA-{datetime.now(timezone.utc).year}-{secrets.token_hex(4).upper()}"
    application = LoanApplication(reference=reference, applicant_id=user.id, product_id=product.id, purpose=payload.purpose.strip(), amount=payload.amount, term_months=payload.term_months, term_days=payload.term_days, default_interest_rate=product.annual_rate)
    db.add(application)
    db.flush()
    run_credit_assessment(db, user, application=application, product=product, triggered_by="application_submitted")
    db.add(LoanApplicationStatusHistory(application_id=application.id, from_status=None, to_status="submitted", changed_by_id=user.id, reason="Customer submitted application"))
    add_application_notification(db, user.id, f"application.submitted:{application.id}", "Loan application submitted", f"Your application {application.reference} was submitted for review.")
    audit(db, user.id, "loan_application.submitted", "loan_application", str(application.id))
    db.commit()
    db.refresh(application)
    return application


def add_application_notification(db: Session, user_id: int, event_key: str, title: str, message: str) -> None:
    if not db.scalar(select(Notification.id).where(Notification.user_id == user_id, Notification.event_key == event_key)):
        db.add(Notification(user_id=user_id, event_key=event_key, title=title, message=message))


APPROVAL_PENDING_STATUSES = ("pending_approval", "awaiting_approval")
APPROVAL_QUEUE_STATUSES = (*APPROVAL_PENDING_STATUSES, "under_review", "approved", "rejected")


def admin_application_payloads(db: Session, applications: list[LoanApplication]) -> list[AdminLoanApplicationOut]:
    """Build safe applicant summaries in bounded queries for admin loan screens."""
    if not applications:
        return []
    applicant_ids = {application.applicant_id for application in applications}
    product_ids = {application.product_id for application in applications}
    application_ids = {application.id for application in applications}
    users = {user.id: user for user in db.scalars(select(User).where(User.id.in_(applicant_ids)))}
    profiles = {profile.user_id: profile for profile in db.scalars(select(CustomerProfile).where(CustomerProfile.user_id.in_(applicant_ids)))}
    progress = {item.customer_id: item for item in db.scalars(select(OnboardingProgress).where(OnboardingProgress.customer_id.in_(applicant_ids)))}
    products = {product.id: product for product in db.scalars(select(LoanProduct).where(LoanProduct.id.in_(product_ids)))}
    histories = list(db.scalars(select(LoanApplicationStatusHistory).where(LoanApplicationStatusHistory.application_id.in_(application_ids), LoanApplicationStatusHistory.to_status.in_(APPROVAL_PENDING_STATUSES)).order_by(LoanApplicationStatusHistory.created_at)))
    actor_ids = {event.changed_by_id for event in histories if event.changed_by_id is not None}
    actors = {user.id: user for user in db.scalars(select(User).where(User.id.in_(actor_ids)))} if actor_ids else {}
    forwarded_events: dict[int, LoanApplicationStatusHistory] = {}
    for event in histories:
        forwarded_events[event.application_id] = event

    result: list[AdminLoanApplicationOut] = []
    for application in applications:
        customer = users.get(application.applicant_id)
        profile = profiles.get(application.applicant_id)
        onboarding = progress.get(application.applicant_id)
        if not customer:
            applicant = None
        else:
            applicant = {
                "id": customer.id,
                "customer_reference": profile.customer_reference if profile else None,
                "full_name": f"{customer.first_name} {customer.last_name}".strip(),
                "photo_url": None,
                "email": customer.email,
                "phone": customer.phone,
                "account_status": "active" if customer.is_active else "suspended",
                "registration_status": profile.onboarding_status if profile else None,
                "kyc_status": profile.kyc_status if profile else "pending",
                "onboarding_completion": onboarding.completion_percent if onboarding else (100 if profile and profile.onboarding_status == "submitted" else 0),
                "registration_date": customer.created_at,
                "employment_category": profile.employment_category if profile else None,
            }
        forwarded = forwarded_events.get(application.id)
        actor = actors.get(forwarded.changed_by_id) if forwarded and forwarded.changed_by_id else None
        payload = AdminLoanApplicationOut.model_validate(application)
        result.append(payload.model_copy(update={
            "applicant": LoanApplicantSummaryOut.model_validate(applicant) if applicant else None,
            "loan_product_name": products.get(application.product_id).name if products.get(application.product_id) else None,
            "forwarded_by_name": f"{actor.first_name} {actor.last_name}".strip() if actor else None,
            "forwarded_at": forwarded.created_at if forwarded else None,
        }))
    return result


def admin_application_history_payloads(db: Session, events: list[LoanApplicationStatusHistory]) -> list[LoanApplicationStatusHistoryOut]:
    actor_ids = {event.changed_by_id for event in events if event.changed_by_id is not None}
    actors = {user.id: user for user in db.scalars(select(User).where(User.id.in_(actor_ids)))} if actor_ids else {}
    return [LoanApplicationStatusHistoryOut.model_validate(event).model_copy(update={
        "actor_name": (f"{actors[event.changed_by_id].first_name} {actors[event.changed_by_id].last_name}".strip() if event.changed_by_id in actors else None),
    }) for event in events]


def transition_application(db: Session, application: LoanApplication, status_value: str, actor_id: int | None, reason: str) -> None:
    allowed = {
        "draft": {"submitted", "withdrawn"},
        "submitted": {"under_review", "pending_approval", "additional_information_required", "withdrawn", "rejected"},
        "under_review": {"additional_information_required", "awaiting_credit_assessment", "rejected"},
        "additional_information_required": {"resubmitted", "withdrawn"},
        "resubmitted": {"under_review", "additional_information_required", "awaiting_credit_assessment", "rejected"},
        "awaiting_credit_assessment": {"under_credit_assessment", "rejected"},
        "under_credit_assessment": {"awaiting_approval", "rejected"},
        "awaiting_approval": {"additional_information_required", "approved", "rejected"},
        "pending_approval": {"under_review", "additional_information_required", "approved", "rejected"},
        "approved": {"offer_issued"},
        "offer_issued": {"offer_accepted", "withdrawn"},
        "offer_accepted": {"awaiting_disbursement"},
        "awaiting_disbursement": {"disbursed"},
    }
    if status_value not in allowed.get(application.status, set()):
        raise HTTPException(status_code=409, detail=f"Application cannot move from {application.status} to {status_value}")
    previous = application.status
    application.status = status_value
    db.add(LoanApplicationStatusHistory(application_id=application.id, from_status=previous, to_status=status_value, changed_by_id=actor_id, reason=reason))


def ensure_application_action_actor(application: LoanApplication, user: User, allowed_roles: set[str]) -> None:
    """Keep legacy role validation while permissions control the action itself."""
    if user.role not in allowed_roles:
        raise HTTPException(status_code=403, detail="You are not authorized to perform this application action")


def ensure_permission(db: Session, user: User, *permissions: str, any_permission: bool = False) -> None:
    allowed = any(has_permission(db, user, code) for code in permissions) if any_permission else all(has_permission(db, user, code) for code in permissions)
    if not allowed:
        raise HTTPException(status_code=403, detail="Insufficient permission")


def users_with_permission(db: Session, permission: str) -> list[User]:
    return [item for item in db.scalars(select(User).where(User.is_active.is_(True), User.role != "customer")) if has_permission(db, item, permission)]


def draft_response(draft: LoanApplicationDraft) -> LoanApplicationDraftOut:
    return LoanApplicationDraftOut(id=draft.id, customer_id=draft.customer_id, product_id=draft.product_id, data=json.loads(draft.data_json or "{}"), status=draft.status, created_at=draft.created_at, updated_at=draft.updated_at)


@app.get("/api/v1/customer/loan-applications/drafts", response_model=list[LoanApplicationDraftOut])
def customer_application_drafts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    return [draft_response(draft) for draft in db.scalars(select(LoanApplicationDraft).where(LoanApplicationDraft.customer_id == user.id, LoanApplicationDraft.status == "draft").order_by(LoanApplicationDraft.updated_at.desc()))]


@app.post("/api/v1/customer/loan-applications/drafts", response_model=LoanApplicationDraftOut, status_code=201)
def create_application_draft(payload: LoanApplicationDraftIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    if payload.product_id is not None and not db.get(LoanProduct, payload.product_id):
        raise HTTPException(status_code=404, detail="Loan product not found")
    draft = LoanApplicationDraft(customer_id=user.id, product_id=payload.product_id, data_json=json.dumps(payload.data))
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft_response(draft)


@app.patch("/api/v1/customer/loan-applications/drafts/{draft_id}", response_model=LoanApplicationDraftOut)
def update_application_draft(draft_id: int, payload: LoanApplicationDraftIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    draft = db.get(LoanApplicationDraft, draft_id)
    if not draft or draft.customer_id != user.id or draft.status != "draft":
        raise HTTPException(status_code=404, detail="Application draft not found")
    draft.product_id = payload.product_id
    draft.data_json = json.dumps(payload.data)
    db.commit()
    db.refresh(draft)
    return draft_response(draft)


@app.post("/api/v1/customer/loan-applications/drafts/{draft_id}/submit", response_model=LoanApplicationOut, status_code=201)
def submit_application_draft(draft_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    draft = db.get(LoanApplicationDraft, draft_id)
    if not draft or draft.customer_id != user.id or draft.status != "draft":
        raise HTTPException(status_code=404, detail="Application draft not found")
    data = json.loads(draft.data_json or "{}")
    product_id = draft.product_id or data.get("product_id")
    product = customer_available_product(db, product_id) if product_id else None
    configuration = product_configuration(db, product.id) if product else None
    if not product:
        raise HTTPException(status_code=422, detail="Select an active loan product")
    try:
        amount = Decimal(str(data.get("amount")))
        term_days_value = data.get("term_days")
        term_days = int(term_days_value) if term_days_value not in (None, "") else None
        term_months = int(data.get("term_months")) if data.get("term_months") not in (None, "") else max(1, (term_days + 29) // 30 if term_days else 1)
    except (TypeError, ValueError, ArithmeticError) as exc:
        raise HTTPException(status_code=422, detail="Amount and repayment duration are required") from exc
    if amount < product.min_amount or amount > product.max_amount:
        raise HTTPException(status_code=422, detail="Amount is outside product limits")
    min_term = configuration.min_term_months if configuration else product.term_months
    max_term = configuration.max_term_months if configuration else product.term_months
    if term_days is not None and product.term_days is not None:
        min_days = product.min_term_days or product.term_days
        max_days = product.max_term_days or product.term_days
        if term_days < min_days or term_days > max_days:
            raise HTTPException(status_code=422, detail="Loan duration is outside product limits")
    elif term_months < min_term or term_months > max_term:
        raise HTTPException(status_code=422, detail="Term is outside product limits")
    reference = f"ATB-LA-{datetime.now(timezone.utc).year}-{secrets.token_hex(4).upper()}"
    application = LoanApplication(reference=reference, applicant_id=user.id, product_id=product.id, purpose=str(data.get("purpose") or "Loan application").strip(), amount=amount, term_months=term_months, term_days=term_days, default_interest_rate=product.annual_rate)
    db.add(application)
    db.flush()
    run_credit_assessment(db, user, application=application, product=product, triggered_by="application_draft_submitted")
    draft.status = "submitted"
    transition = LoanApplicationStatusHistory(application_id=application.id, from_status=None, to_status="submitted", changed_by_id=user.id, reason="Customer submitted saved application")
    db.add(transition)
    add_application_notification(db, user.id, f"application.submitted:{application.id}", "Loan application submitted", f"Your application {application.reference} was submitted for review.")
    audit(db, user.id, "loan_application.submitted", "loan_application", str(application.id), "source=draft")
    db.commit()
    db.refresh(application)
    return application


@app.get("/api/v1/loan-applications", response_model=list[LoanApplicationOut])
def list_applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(LoanApplication)
    if user.role == "customer":
        query = query.where(LoanApplication.applicant_id == user.id)
    elif user.role not in {"super_admin", "administrator", "loan_officer", "credit_officer", "approving_officer", "management"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    return list(db.scalars(query.order_by(LoanApplication.created_at.desc())))


@app.get("/api/v1/customer/loan-applications", response_model=list[LoanApplicationOut])
def customer_applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    return list(db.scalars(select(LoanApplication).where(LoanApplication.applicant_id == user.id).order_by(LoanApplication.created_at.desc())))


@app.get("/api/v1/admin/loan-applications", response_model=list[AdminLoanApplicationOut])
def admin_applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "applications.view")
    applications = list(db.scalars(select(LoanApplication).order_by(LoanApplication.created_at.desc())))
    return admin_application_payloads(db, applications)


@app.get("/api/v1/admin/loan-approvals", response_model=list[AdminLoanApplicationOut])
def admin_loan_approvals(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "loan_approvals.view")
    applications = list(db.scalars(select(LoanApplication).where(LoanApplication.status.in_(APPROVAL_QUEUE_STATUSES)).order_by(LoanApplication.updated_at.desc())))
    return admin_application_payloads(db, applications)


@app.get("/api/v1/admin/loan-approvals/count")
def admin_loan_approval_count(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "loan_approvals.view")
    return {"count": db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status.in_(APPROVAL_PENDING_STATUSES))) or 0}


@app.get("/api/v1/admin/loan-applications/{application_id}", response_model=AdminLoanApplicationOut)
def admin_application_detail(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "applications.view", "loan_approvals.view", any_permission=True)
    application = db.get(LoanApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    return admin_application_payloads(db, [application])[0]


@app.get("/api/v1/customer/loan-applications/{application_id}", response_model=LoanApplicationOut)
def customer_application_detail(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    return application


@app.get("/api/v1/customer/loan-applications/{application_id}/history", response_model=list[LoanApplicationStatusHistoryOut])
def customer_application_history(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    return list(db.scalars(select(LoanApplicationStatusHistory).where(LoanApplicationStatusHistory.application_id == application_id).order_by(LoanApplicationStatusHistory.created_at)))


@app.post("/api/v1/customer/loan-applications/{application_id}/withdraw", response_model=LoanApplicationOut)
def withdraw_customer_application(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    transition_application(db, application, "withdrawn", user.id, payload.reason)
    add_application_notification(db, user.id, f"application.withdrawn:{application.id}", "Loan application withdrawn", f"Application {application.reference} was withdrawn.")
    audit(db, user.id, "loan_application.withdrawn", "loan_application", str(application.id), payload.reason)
    db.commit()
    db.refresh(application)
    return application


@app.post("/api/v1/admin/loan-applications/{application_id}/request-correction", response_model=LoanApplicationOut)
def request_application_correction(application_id: int, payload: LoanApplicationCorrectionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "applications.request_correction", "loan_approvals.return_for_review", any_permission=True)
    application = db.get(LoanApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    transition_application(db, application, "additional_information_required", user.id, payload.reason)
    db.add(LoanApplicationCorrection(application_id=application.id, requested_by_id=user.id, reason=payload.reason, requested_fields_json=json.dumps(payload.requested_fields)))
    add_application_notification(db, application.applicant_id, f"application.correction:{application.id}:{application.updated_at}", "Additional information required", payload.reason)
    audit(db, user.id, "loan_application.correction_requested", "loan_application", str(application.id), payload.reason)
    db.commit()
    db.refresh(application)
    return application


@app.post("/api/v1/customer/loan-applications/{application_id}/resubmit", response_model=LoanApplicationOut)
def resubmit_customer_application(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    transition_application(db, application, "resubmitted", user.id, payload.reason)
    add_application_notification(db, user.id, f"application.resubmitted:{application.id}:{application.updated_at}", "Loan application resubmitted", f"Application {application.reference} was resubmitted for review.")
    audit(db, user.id, "loan_application.resubmitted", "loan_application", str(application.id), payload.reason)
    db.commit()
    db.refresh(application)
    return application


@app.get("/api/v1/admin/loan-applications/{application_id}/history", response_model=list[LoanApplicationStatusHistoryOut])
def admin_application_history(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "applications.view", "loan_approvals.view", any_permission=True)
    if not db.get(LoanApplication, application_id):
        raise HTTPException(status_code=404, detail="Application not found")
    events = list(db.scalars(select(LoanApplicationStatusHistory).where(LoanApplicationStatusHistory.application_id == application_id).order_by(LoanApplicationStatusHistory.created_at)))
    return admin_application_history_payloads(db, events)


@app.post("/api/v1/admin/loan-applications/{application_id}/submit-for-approval", response_model=LoanApplicationOut)
def submit_for_approval(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "applications.forward_for_approval")
    application = db.get(LoanApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    if application.status in APPROVAL_PENDING_STATUSES:
        return application
    if application.status != "submitted":
        raise HTTPException(status_code=409, detail="Application is not ready for approval review")
    application.initiated_by_id = user.id
    transition_application(db, application, "pending_approval", user.id, payload.reason)
    for approver in users_with_permission(db, "loan_approvals.view"):
        add_application_notification(db, approver.id, f"application.forwarded:{application.id}", "Loan application awaiting approval", f"Application {application.reference} is ready for approval review.")
    audit(db, user.id, "loan_application.submitted_for_approval", "loan_application", str(application.id), payload.reason)
    db.commit()
    db.refresh(application)
    return application


@app.post("/api/v1/admin/loan-applications/{application_id}/interest-adjustment", response_model=LoanApplicationOut)
def propose_application_interest_adjustment(application_id: int, payload: ApplicationInterestAdjustmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "applications.adjust_interest")
    application = db.get(LoanApplication, application_id)
    if not application or application.status not in {"submitted", "under_review", *APPROVAL_PENDING_STATUSES}:
        raise HTTPException(status_code=409, detail="Interest can only be adjusted during application review")
    product = db.get(LoanProduct, application.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product not found")
    if payload.proposed_rate > 100:
        raise HTTPException(status_code=422, detail="Interest rate cannot exceed 100 percent")
    previous_rate = application.approved_interest_rate or application.proposed_interest_rate or application.default_interest_rate or product.annual_rate
    application.default_interest_rate = application.default_interest_rate or product.annual_rate
    application.proposed_interest_rate = payload.proposed_rate
    # The adjustment is effective immediately for this application. It does
    # not alter the product default and no second adjustment approval is used.
    application.approved_interest_rate = payload.proposed_rate
    application.interest_adjustment_reason = payload.reason.strip()
    application.interest_adjustment_requested_by_id = user.id
    application.interest_adjustment_approved_by_id = user.id
    application.interest_adjustment_requested_at = datetime.now(timezone.utc)
    application.interest_adjustment_approved_at = datetime.now(timezone.utc)
    application.terms_version = (application.terms_version or 1) + 1
    db.add(LoanApplicationStatusHistory(application_id=application.id, from_status=application.status, to_status=application.status, changed_by_id=user.id, reason=f"Interest adjusted from {previous_rate}% to {payload.proposed_rate}%. {payload.reason.strip()}"))
    audit(db, user.id, "loan_application.interest_adjustment_saved", "loan_application", str(application.id), f"from_rate={previous_rate};to_rate={payload.proposed_rate};reason={payload.reason.strip()}")
    db.commit()
    db.refresh(application)
    return application


@app.post("/api/v1/admin/loan-applications/{application_id}/approve-interest-adjustment", response_model=LoanApplicationOut)
def approve_application_interest_adjustment(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    raise HTTPException(status_code=410, detail="Separate interest adjustment approval has been retired; save the adjusted rate directly")


@app.post("/api/v1/admin/loan-applications/{application_id}/approve", response_model=OfferOut)
def approve_application(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "loan_approvals.approve")
    application = db.scalar(select(LoanApplication).where(LoanApplication.id == application_id).with_for_update())
    if not application or application.status not in APPROVAL_PENDING_STATUSES:
        raise HTTPException(status_code=409, detail="Application is not pending approval")
    latest_assessment = db.scalar(select(CreditAssessment).where(CreditAssessment.application_id == application.id).order_by(CreditAssessment.created_at.desc()))
    unfavorable_recommendations = {"not_eligible", "conditionally_eligible"}
    if latest_assessment and latest_assessment.recommendation in unfavorable_recommendations and (not payload.assessment_reviewed or not payload.override_reason or len(payload.override_reason.strip()) < 3):
        raise HTTPException(status_code=409, detail="This assessment is not fully eligible. Confirm the assessment review and provide an override reason before approval.")
    if latest_assessment and latest_assessment.recommendation in unfavorable_recommendations:
        db.add(CreditAssessmentReview(assessment_id=latest_assessment.id, reviewer_id=user.id, decision="approved_with_override", reason=payload.override_reason.strip(), override=True))
        audit(db, user.id, "credit_assessment.override", "credit_assessment", str(latest_assessment.id), payload.override_reason.strip())
    product = db.get(LoanProduct, application.product_id)
    configuration = product_configuration(db, product.id) if product else None
    selected = automatic_offer_template(db, application.product_id)
    if not selected:
        raise HTTPException(status_code=409, detail="No published offer-letter template is assigned to this loan product. Assign and publish a template before approving the loan.")
    selected_template, selected_version, _ = selected
    contractual_rate = application.approved_interest_rate or application.default_interest_rate or product.annual_rate
    try:
        terms = quote(application.amount, contractual_rate, application.term_months, product.interest_method, configuration.rate_period if configuration else "annual", application.term_days)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    offer = current_offer(db, application.id)
    if offer and offer.status != "issued":
        raise HTTPException(status_code=409, detail="Application already has a finalised offer")
    if not offer:
        offer = LoanOffer(application_id=application.id, version=1, offer_template_id=selected_template.id, offer_template_version=selected_version.version, principal=terms["principal"], interest_amount=terms["interest_amount"], total_repayable=terms["total_repayable"], installment_amount=terms["installment_amount"], status="issued")
        db.add(offer)
    else:
        offer.version += 1
        offer.principal = terms["principal"]
        offer.interest_amount = terms["interest_amount"]
        offer.total_repayable = terms["total_repayable"]
        offer.installment_amount = terms["installment_amount"]
        offer.offer_template_id = selected_template.id
        offer.offer_template_version = selected_version.version
        offer.status = "issued"
        offer.accepted_at = None
    db.flush()
    generate_offer_document(db, application, offer, settings, user.id)
    transition_application(db, application, "approved", user.id, payload.reason)
    audit(db, user.id, "loan_application.approved", "loan_application", str(application.id), f"{payload.reason};offer_template_id={selected_template.id};offer_template_version={selected_version.version}")
    add_application_notification(db, application.applicant_id, f"application.approved:{application.id}", "Loan application approved", f"Your application {application.reference} has been approved. Your offer is ready for review.")
    db.commit()
    db.refresh(offer)
    return offer_payload(db, offer)


@app.get("/api/v1/admin/loan-applications/{application_id}/offer-letter-templates")
def application_offer_letter_templates(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "loan_approvals.view", "loan_approvals.approve", "applications.view", any_permission=True)
    application = db.get(LoanApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    return [{"id": template.id, "name": template.name, "version": version.version, "is_default": is_default} for template, version, is_default in eligible_offer_templates(db, application.product_id)]


@app.post("/api/v1/admin/loan-applications/{application_id}/reject", response_model=LoanApplicationOut)
def reject_application(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "loan_approvals.reject")
    application = db.get(LoanApplication, application_id)
    if not application or application.status not in {"submitted", *APPROVAL_PENDING_STATUSES}:
        raise HTTPException(status_code=409, detail="Application cannot be rejected in its current state")
    transition_application(db, application, "rejected", user.id, payload.reason)
    add_application_notification(db, application.applicant_id, f"application.rejected:{application.id}:{application.updated_at}", "Loan application decision", f"Your application {application.reference} was rejected. {payload.reason}")
    audit(db, user.id, "loan_application.rejected", "loan_application", str(application.id), payload.reason)
    db.commit()
    db.refresh(application)
    return application


@app.get("/api/v1/loan-applications/{application_id}/offer", response_model=OfferOut)
def get_offer(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    application = db.get(LoanApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    if user.role == "customer" and application.applicant_id != user.id:
        raise HTTPException(status_code=404, detail="Application not found")
    if user.role != "customer" and user.role not in {"super_admin", "administrator", "approving_officer", "management"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    offer = current_offer(db, application_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not issued")
    if offer.status == "issued" and settings.offer_letter_validity_days:
        issued_at = offer.issued_at.replace(tzinfo=timezone.utc) if offer.issued_at.tzinfo is None else offer.issued_at
        if datetime.now(timezone.utc) >= issued_at + timedelta(days=settings.offer_letter_validity_days):
            offer.status = "expired"
            db.commit()
    document = db.scalar(select(LoanOfferDocument).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version))
    if not document or (not document.template_version.startswith("custom-") and document.template_version != settings.offer_letter_template_version and not db.scalar(select(LoanOfferAcceptance.id).where(LoanOfferAcceptance.offer_id == offer.id))):
        generate_offer_document(db, application, offer, settings, user.id)
        db.commit()
    return offer_payload(db, offer)


@app.get("/api/v1/customer/offer-letters", response_model=list[OfferOut])
def customer_offer_letters(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Return every current offer belonging to the signed-in customer.

    The customer portal must not infer offer visibility from application status:
    an issued offer can be expired, accepted, withdrawn or attached to a later
    workflow state. The offer record is the source of truth for this page.
    """
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer access required")
    applications = db.scalars(select(LoanApplication).where(LoanApplication.applicant_id == user.id)).all()
    offers = []
    for application in applications:
        offer = current_offer(db, application.id)
        if offer:
            offers.append(offer_payload(db, offer))
    offers.sort(key=lambda item: item["issued_at"], reverse=True)
    return offers


@app.post("/api/v1/loan-applications/{application_id}/accept-offer", response_model=OfferOut)
def accept_offer(application_id: int, request: Request, payload: OfferAcceptanceIn | None = None, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    offer = current_offer(db, application_id)
    if not offer:
        raise HTTPException(status_code=409, detail="Offer is not available for acceptance")
    issued_at = offer.issued_at.replace(tzinfo=timezone.utc) if offer.issued_at.tzinfo is None else offer.issued_at
    if offer.status == "issued" and settings.offer_letter_validity_days and datetime.now(timezone.utc) >= issued_at + timedelta(days=settings.offer_letter_validity_days):
        offer.status = "expired"
        db.commit()
    if offer.status != "issued":
        raise HTTPException(status_code=409, detail="Offer is not available for acceptance")
    existing_acceptance = db.scalar(select(LoanOfferAcceptance).where(LoanOfferAcceptance.offer_id == offer.id))
    if existing_acceptance:
        raise HTTPException(status_code=409, detail="This offer has already been accepted")
    legacy_development_acceptance = payload is None
    if legacy_development_acceptance and settings.app_env != "development":
        raise HTTPException(status_code=422, detail="Electronic signature and acceptance declaration are required")
    if legacy_development_acceptance:
        payload = OfferAcceptanceIn(offer_version=offer.version, document_sha256="0" * 64, signature_method="typed", typed_signature=f"{user.first_name} {user.last_name}", declaration_accepted=True, acceptance_declaration="Development smoke-test acceptance; this path is unavailable outside development.")
    if payload.offer_version != offer.version:
        raise HTTPException(status_code=409, detail="This offer version is no longer current")
    document = db.scalar(select(LoanOfferDocument).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version))
    if not document:
        generate_offer_document(db, application, offer, settings, user.id)
        db.flush()
        document = db.scalar(select(LoanOfferDocument).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version))
    if not document or (not legacy_development_acceptance and payload.document_sha256.casefold() != document.sha256.casefold()):
        raise HTTPException(status_code=409, detail="The offer document has changed. Refresh and review the current version.")
    if settings.offer_letter_validity_days and datetime.now(timezone.utc) > issued_at + timedelta(days=settings.offer_letter_validity_days):
        raise HTTPException(status_code=409, detail="This offer has expired")
    profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == user.id))
    registered_name = " ".join(part for part in [user.first_name, profile.other_names if profile else None, user.last_name] if part).strip()
    if payload.signature_method == "typed" and normalized_name(payload.typed_signature or "") != normalized_name(registered_name):
        raise HTTPException(status_code=422, detail="Typed signature must match your registered full legal name")
    acceptance_reference = f"ATB-ACC-{datetime.now(timezone.utc).year}-{secrets.token_hex(5).upper()}"
    signature_storage_name = store_signature_image(payload.signature_data, acceptance_reference) if payload.signature_method == "drawn" else None
    acceptance = LoanOfferAcceptance(offer_id=offer.id, application_id=application.id, customer_id=user.id, offer_reference=document.offer_reference, offer_version=offer.version, template_version=document.template_version, original_document_sha256=document.sha256, signature_method=payload.signature_method, typed_signature=payload.typed_signature.strip() if payload.typed_signature else None, signature_storage_name=signature_storage_name, acceptance_declaration=payload.acceptance_declaration.strip(), acceptance_reference=acceptance_reference, status="legacy_development" if legacy_development_acceptance else ("accepted" if settings.offer_letter_live_enabled else "preview_accepted"), user_agent=request.headers.get("user-agent"))
    db.add(acceptance)
    db.flush()
    offer.status = "accepted"
    offer.accepted_at = datetime.now(timezone.utc)
    application.status = "offer_accepted"
    generate_accepted_offer_document(db, document, acceptance, settings)
    audit(db, user.id, "loan_offer.accepted", "loan_offer", str(offer.id), f"acceptance_reference={acceptance_reference};signature_method={payload.signature_method};document_status={document.status}")
    add_application_notification(db, user.id, f"offer.accepted:{offer.id}", "Loan offer accepted", f"Your offer {document.offer_reference} was accepted and is awaiting authorised disbursement.")
    db.commit()
    db.refresh(offer)
    return offer_payload(db, offer)


@app.post("/api/v1/loan-applications/{application_id}/decline-offer", response_model=OfferOut)
def decline_offer(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    offer = current_offer(db, application_id, ("issued",))
    if not offer:
        raise HTTPException(status_code=409, detail="Offer is not available to decline")
    offer.status = "declined"
    application.status = "offer_declined"
    audit(db, user.id, "loan_offer.declined", "loan_offer", str(offer.id), payload.reason.strip())
    add_application_notification(db, user.id, f"offer.declined:{offer.id}", "Loan offer declined", f"Your offer for {application.reference} was declined.")
    db.commit()
    db.refresh(offer)
    return offer_payload(db, offer)


@app.get("/api/v1/customer/loan-applications/{application_id}/offer/document")
def customer_offer_document(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    offer = current_offer(db, application_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not issued")
    if not db.scalar(select(LoanOfferDocument.id).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version)):
        generate_offer_document(db, application, offer, settings, user.id)
        db.commit()
    document, path = offer_document_file(db, offer)
    return FileResponse(path, media_type=document.mime_type, filename=f"Atbridge-Loan-Offer-{document.offer_reference}-V{offer.version}.pdf", content_disposition_type="inline")


@app.get("/api/v1/customer/loan-applications/{application_id}/offer/download")
def customer_offer_download(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    offer = current_offer(db, application_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not issued")
    if not db.scalar(select(LoanOfferDocument.id).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version)):
        generate_offer_document(db, application, offer, settings, user.id)
        db.commit()
    document, path = offer_document_file(db, offer)
    audit(db, user.id, "loan_offer.document_downloaded", "loan_offer_document", str(document.id))
    db.commit()
    return FileResponse(path, media_type=document.mime_type, filename=f"Atbridge-Loan-Offer-{document.offer_reference}-V{offer.version}.pdf", content_disposition_type="attachment")


@app.get("/api/v1/customer/loan-applications/{application_id}/offer/accepted-document")
def customer_accepted_offer_document(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    offer = current_offer(db, application_id, ("accepted",))
    if not offer:
        raise HTTPException(status_code=404, detail="Accepted offer not found")
    document, path = accepted_offer_document_file(db, offer)
    return FileResponse(path, media_type=document.mime_type, filename=f"Atbridge-Loan-Offer-{offer.id}-accepted.pdf", content_disposition_type="inline")


@app.get("/api/v1/customer/loan-applications/{application_id}/offer/accepted-download")
def customer_accepted_offer_download(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    offer = current_offer(db, application_id, ("accepted",))
    if not offer:
        raise HTTPException(status_code=404, detail="Accepted offer not found")
    document, path = accepted_offer_document_file(db, offer)
    audit(db, user.id, "loan_offer.accepted_document_downloaded", "loan_offer_accepted_document", str(document.id))
    db.commit()
    return FileResponse(path, media_type=document.mime_type, filename=f"Atbridge-Loan-Offer-{offer.id}-accepted.pdf", content_disposition_type="attachment")


@app.get("/api/v1/admin/loan-applications/{application_id}/offer/document")
def admin_offer_document(application_id: int, auth=Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, auth, "loan_offers.view")
    application = db.get(LoanApplication, application_id)
    offer = current_offer(db, application_id) if application else None
    if not application or not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    if not db.scalar(select(LoanOfferDocument.id).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version)):
        generate_offer_document(db, application, offer, settings, auth.id)
        db.commit()
    document, path = offer_document_file(db, offer)
    return FileResponse(path, media_type=document.mime_type, filename=f"Atbridge-Loan-Offer-{document.offer_reference}-V{offer.version}.pdf", content_disposition_type="inline")


@app.get("/api/v1/admin/loan-applications/{application_id}/offer/accepted-document")
def admin_accepted_offer_document(application_id: int, auth=Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, auth, "loan_offers.view")
    application = db.get(LoanApplication, application_id)
    offer = current_offer(db, application_id, ("accepted",)) if application else None
    if not application or not offer:
        raise HTTPException(status_code=404, detail="Accepted offer not found")
    document, path = accepted_offer_document_file(db, offer)
    return FileResponse(path, media_type=document.mime_type, filename=f"Atbridge-Loan-Offer-{offer.id}-accepted.pdf", content_disposition_type="inline")


@app.get("/api/v1/admin/loan-applications/{application_id}/offer/acceptance")
def admin_offer_acceptance(application_id: int, auth=Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, auth, "loan_offers.view")
    application = db.get(LoanApplication, application_id)
    offer = current_offer(db, application_id) if application else None
    acceptance = db.scalar(select(LoanOfferAcceptance).where(LoanOfferAcceptance.offer_id == offer.id)) if offer else None
    if not application or not offer or not acceptance:
        raise HTTPException(status_code=404, detail="Acceptance record not found")
    customer = db.get(User, acceptance.customer_id)
    accepted_document = db.scalar(select(LoanOfferAcceptedDocument).where(LoanOfferAcceptedDocument.acceptance_id == acceptance.id))
    return {
        "acceptance_reference": acceptance.acceptance_reference,
        "offer_reference": acceptance.offer_reference,
        "offer_version": acceptance.offer_version,
        "customer_name": f"{customer.first_name} {customer.last_name}" if customer else "Authenticated customer",
        "signature_method": acceptance.signature_method,
        "typed_signature": acceptance.typed_signature,
        "acceptance_declaration": acceptance.acceptance_declaration,
        "accepted_at": acceptance.accepted_at,
        "status": acceptance.status,
        "original_document_sha256": acceptance.original_document_sha256,
        "accepted_document_available": bool(accepted_document),
    }


@app.post("/api/v1/admin/loan-applications/{application_id}/disburse", response_model=LoanOut, status_code=201)
def disburse_application(application_id: int, payload: DisbursementIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator", "accountant")(user)
    application = db.get(LoanApplication, application_id)
    if not application or application.status != "offer_accepted":
        raise HTTPException(status_code=409, detail="Disbursement requires an accepted offer")
    existing_disbursement = db.scalar(select(Disbursement).where(Disbursement.idempotency_key == payload.idempotency_key))
    if existing_disbursement:
        return db.get(Loan, existing_disbursement.loan_id)
    existing_loan = db.scalar(select(Loan).where(Loan.application_id == application_id))
    if existing_loan:
        raise HTTPException(status_code=409, detail="Application has already been disbursed")
    offer = current_offer(db, application_id, ("accepted",))
    if not offer:
        raise HTTPException(status_code=409, detail="Accepted offer not found")
    offer_document = db.scalar(select(LoanOfferDocument).where(LoanOfferDocument.offer_id == offer.id, LoanOfferDocument.offer_version == offer.version))
    acceptance = db.scalar(select(LoanOfferAcceptance).where(LoanOfferAcceptance.offer_id == offer.id, LoanOfferAcceptance.offer_version == offer.version, LoanOfferAcceptance.status.in_(("accepted", "legacy_development"))))
    legacy_development_acceptance = bool(acceptance and acceptance.status == "legacy_development" and settings.app_env == "development")
    if (not offer_document or offer_document.status != "generated" or not settings.offer_letter_live_enabled) and not legacy_development_acceptance:
        raise HTTPException(status_code=409, detail="Disbursement requires an approved live offer document")
    if not acceptance:
        raise HTTPException(status_code=409, detail="Disbursement requires a completed customer acceptance")
    loan = Loan(reference=f"ATL-{secrets.token_hex(5).upper()}", application_id=application.id, customer_id=application.applicant_id, product_id=application.product_id, principal=offer.principal, interest_amount=offer.interest_amount, total_repayable=offer.total_repayable, principal_outstanding=offer.principal, interest_outstanding=offer.interest_amount, term_months=application.term_months, term_days=application.term_days, status="active")
    db.add(loan)
    db.flush()
    terms = {"principal": offer.principal, "interest_amount": offer.interest_amount, "installment_amount": offer.installment_amount, "term_months": application.term_months}
    db.add_all(build_schedule(loan.id, date.today(), terms))
    accounts = ledger_accounts(db)
    post_balanced_entry(db, source_type="disbursement", source_id=str(loan.id), description=f"Loan disbursement {loan.reference}", actor_id=user.id, lines=[(accounts["loan_receivable"], loan.principal, Decimal("0"), loan.id), (accounts["cash"], Decimal("0"), loan.principal, loan.id)])
    db.add(Disbursement(loan_id=loan.id, reference=f"DSB-{secrets.token_hex(6).upper()}", idempotency_key=payload.idempotency_key, amount=loan.principal, recorded_by_id=user.id))
    application.status = "disbursed"
    audit(db, user.id, "loan.disbursed", "loan", str(loan.id))
    db.commit()
    db.refresh(loan)
    return loan


@app.get("/api/v1/loans", response_model=list[LoanOut])
def list_loans(user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Loan)
    if user.role == "customer":
        query = query.where(Loan.customer_id == user.id)
    elif user.role not in {"super_admin", "administrator", "accountant", "loan_officer", "credit_officer", "approving_officer", "management", "recovery_officer"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    return list(db.scalars(query.order_by(Loan.disbursed_at.desc())))


@app.get("/api/v1/loans/{loan_id}", response_model=LoanOut)
def loan_detail(loan_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if user.role == "customer" and loan.customer_id != user.id:
        raise HTTPException(status_code=404, detail="Loan not found")
    if user.role != "customer" and user.role not in {"super_admin", "administrator", "accountant", "loan_officer", "credit_officer", "approving_officer", "management", "recovery_officer"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    return loan


@app.get("/api/v1/loans/{loan_id}/statement", response_model=LoanStatementOut)
def loan_statement(loan_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    loan = db.get(Loan, loan_id)
    if not loan or (user.role == "customer" and loan.customer_id != user.id):
        raise HTTPException(status_code=404, detail="Loan not found")
    if user.role != "customer" and user.role not in {"super_admin", "administrator", "accountant", "loan_officer", "credit_officer", "approving_officer", "management", "collection_agent", "recovery_officer"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    disbursement = db.scalar(select(Disbursement).where(Disbursement.loan_id == loan.id))
    entries: list[StatementEntryOut] = []
    if disbursement:
        entries.append(StatementEntryOut(date=disbursement.confirmed_at.date().isoformat(), reference=disbursement.reference, entry_type="disbursement", amount=disbursement.amount))
    repayments = list(db.scalars(select(Repayment).where(Repayment.loan_id == loan.id).order_by(Repayment.received_at)))
    entries.extend(StatementEntryOut(date=repayment.received_at.date().isoformat(), reference=repayment.reference, entry_type="repayment", amount=repayment.amount, principal_allocated=repayment.principal_allocated, interest_allocated=repayment.interest_allocated) for repayment in repayments)
    return LoanStatementOut(loan_id=loan.id, reference=loan.reference, principal=loan.principal, total_repayable=loan.total_repayable, principal_outstanding=loan.principal_outstanding, interest_outstanding=loan.interest_outstanding, entries=entries)


@app.post("/api/v1/loans/{loan_id}/repayments", response_model=RepaymentOut, status_code=201)
def record_repayment(loan_id: int, payload: RepaymentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if user.role == "customer" and loan.customer_id != user.id:
        raise HTTPException(status_code=404, detail="Loan not found")
    if user.role != "customer" and user.role not in {"super_admin", "administrator", "accountant", "collection_agent"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    duplicate = db.scalar(select(Repayment).where(Repayment.idempotency_key == payload.idempotency_key))
    if duplicate:
        return duplicate
    outstanding = money(loan.principal_outstanding + loan.interest_outstanding)
    if payload.amount > outstanding:
        raise HTTPException(status_code=422, detail="Repayment exceeds the outstanding balance")
    interest_allocated = min(money(payload.amount), money(loan.interest_outstanding))
    principal_allocated = money(payload.amount - interest_allocated)
    repayment = Repayment(loan_id=loan.id, reference=f"RCP-{secrets.token_hex(6).upper()}", idempotency_key=payload.idempotency_key, amount=money(payload.amount), interest_allocated=interest_allocated, principal_allocated=principal_allocated, recorded_by_id=user.id)
    db.add(repayment)
    loan.interest_outstanding = money(loan.interest_outstanding - interest_allocated)
    loan.principal_outstanding = money(loan.principal_outstanding - principal_allocated)
    remaining_interest, remaining_principal = interest_allocated, principal_allocated
    for installment in db.scalars(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id).order_by(LoanInstallment.installment_number)):
        interest_due = money(installment.interest_due - installment.interest_paid)
        interest_part = min(remaining_interest, interest_due)
        installment.interest_paid = money(installment.interest_paid + interest_part)
        remaining_interest -= interest_part
        principal_due = money(installment.principal_due - installment.principal_paid)
        principal_part = min(remaining_principal, principal_due)
        installment.principal_paid = money(installment.principal_paid + principal_part)
        remaining_principal -= principal_part
        if installment.principal_paid >= installment.principal_due and installment.interest_paid >= installment.interest_due:
            installment.status = "paid"
    if loan.principal_outstanding == 0 and loan.interest_outstanding == 0:
        loan.status = "settled"
    accounts = ledger_accounts(db)
    post_balanced_entry(db, source_type="repayment", source_id=str(repayment.id), description=f"Repayment {repayment.reference}", actor_id=user.id, lines=[(accounts["cash"], payload.amount, Decimal("0"), loan.id), (accounts["loan_receivable"], Decimal("0"), principal_allocated, loan.id), (accounts["interest_income"], Decimal("0"), interest_allocated, loan.id)])
    audit(db, user.id, "loan.repayment.recorded", "repayment", str(repayment.id))
    db.commit()
    db.refresh(repayment)
    return repayment


@app.post("/api/v1/admin/loans/{loan_id}/settle", response_model=LoanOut)
def settle_loan(loan_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator", "accountant", "recovery_officer")(user)
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if loan.status == "settled":
        return loan
    if loan.principal_outstanding != 0 or loan.interest_outstanding != 0:
        raise HTTPException(status_code=409, detail="Loan can only be settled after the authoritative balance reaches zero")
    loan.status = "settled"
    audit(db, user.id, "loan.settled", "loan", str(loan.id), payload.reason)
    db.commit()
    db.refresh(loan)
    return loan


@app.post("/api/v1/loans/{loan_id}/interest-adjustments", response_model=InterestAdjustmentOut, status_code=201)
def propose_interest_adjustment(loan_id: int, payload: InterestAdjustmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator", "loan_officer", "credit_officer", "compliance_officer", "approving_officer")(user)
    loan = db.get(Loan, loan_id)
    if not loan or loan.status not in {"active", "overdue"}:
        raise HTTPException(status_code=409, detail="Only active or overdue loans can be adjusted")
    duplicate = db.scalar(select(InterestAdjustment).where(InterestAdjustment.idempotency_key == payload.idempotency_key))
    if duplicate:
        return duplicate
    new_interest = money(loan.principal * payload.proposed_rate / Decimal("100"))
    paid_interest = money(loan.interest_amount - loan.interest_outstanding)
    new_outstanding = money(new_interest - paid_interest)
    if new_outstanding < 0:
        raise HTTPException(status_code=422, detail="Proposed interest is below interest already paid")
    adjustment = InterestAdjustment(loan_id=loan.id, initiated_by_id=user.id, idempotency_key=payload.idempotency_key, old_interest_amount=loan.interest_amount, new_interest_amount=new_interest, old_outstanding_interest=loan.interest_outstanding, new_outstanding_interest=new_outstanding, proposed_rate=payload.proposed_rate, reason=payload.reason, effective_date=payload.effective_date)
    db.add(adjustment)
    db.flush()
    audit(db, user.id, "interest_adjustment.proposed", "interest_adjustment", str(adjustment.id), payload.reason)
    db.commit()
    db.refresh(adjustment)
    return adjustment


@app.post("/api/v1/admin/interest-adjustments/{adjustment_id}/approve", response_model=InterestAdjustmentOut)
def approve_interest_adjustment(adjustment_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator", "approving_officer")(user)
    adjustment = db.get(InterestAdjustment, adjustment_id)
    if not adjustment or adjustment.status != "submitted":
        raise HTTPException(status_code=409, detail="Adjustment is not pending approval")
    if adjustment.initiated_by_id == user.id:
        raise HTTPException(status_code=409, detail="The initiating officer cannot approve this adjustment")
    adjustment.approved_by_id = user.id
    adjustment.approved_at = datetime.now(timezone.utc)
    adjustment.status = "approved"
    audit(db, user.id, "interest_adjustment.approved", "interest_adjustment", str(adjustment.id), payload.reason)
    db.commit()
    db.refresh(adjustment)
    return adjustment


@app.post("/api/v1/admin/interest-adjustments/{adjustment_id}/apply", response_model=InterestAdjustmentOut)
def apply_interest_adjustment(adjustment_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator", "accountant")(user)
    adjustment = db.get(InterestAdjustment, adjustment_id)
    if not adjustment or adjustment.status != "approved":
        raise HTTPException(status_code=409, detail="Adjustment is not approved")
    if adjustment.approved_by_id == user.id:
        raise HTTPException(status_code=409, detail="The approving officer cannot apply this adjustment")
    loan = db.get(Loan, adjustment.loan_id)
    if not loan or loan.status not in {"active", "overdue"}:
        raise HTTPException(status_code=409, detail="Loan is no longer eligible for adjustment")
    if date.fromisoformat(adjustment.effective_date) > date.today():
        raise HTTPException(status_code=409, detail="Adjustment effective date has not arrived")
    if money(loan.interest_amount) != money(adjustment.old_interest_amount) or money(loan.interest_outstanding) != money(adjustment.old_outstanding_interest):
        raise HTTPException(status_code=409, detail="Adjustment preview is stale; create a new proposal")
    delta = money(adjustment.new_interest_amount - adjustment.old_interest_amount)
    loan.interest_amount = adjustment.new_interest_amount
    loan.interest_outstanding = adjustment.new_outstanding_interest
    loan.total_repayable = money(loan.principal + loan.interest_amount)
    loan.schedule_version += 1
    unpaid = list(db.scalars(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id, LoanInstallment.status != "paid").order_by(LoanInstallment.installment_number)))
    remaining = adjustment.new_outstanding_interest
    for index, installment in enumerate(unpaid, start=1):
        interest_due = money(remaining / (len(unpaid) - index + 1)) if index < len(unpaid) else money(remaining)
        installment.interest_due = money(installment.interest_paid + interest_due)
        remaining -= interest_due
    if delta != 0:
        accounts = ledger_accounts(db)
        if delta > 0:
            lines = [(accounts["loan_receivable"], delta, Decimal("0"), loan.id), (accounts["interest_income"], Decimal("0"), delta, loan.id)]
        else:
            lines = [(accounts["interest_income"], -delta, Decimal("0"), loan.id), (accounts["loan_receivable"], Decimal("0"), -delta, loan.id)]
        post_balanced_entry(db, source_type="interest_adjustment", source_id=str(adjustment.id), description=f"Interest adjustment for {loan.reference}", actor_id=user.id, lines=lines)
    adjustment.status = "applied"
    adjustment.applied_at = datetime.now(timezone.utc)
    audit(db, user.id, "interest_adjustment.applied", "interest_adjustment", str(adjustment.id))
    db.commit()
    db.refresh(adjustment)
    return adjustment


@app.get("/api/v1/admin/audit-events", response_model=list[AuditEventOut])
def audit_events(_: User = Depends(require_roles("super_admin", "administrator", "management")), db: Session = Depends(get_db)):
    return list(db.scalars(select(AuditEvent).order_by(AuditEvent.created_at.desc()).limit(200)))


def theme_response(theme: ThemeSetting | None) -> ThemeOut:
    if not theme:
        return ThemeOut(id=0, name="Emerald Navy", light={}, dark={}, published=True, updated_at=datetime.now(timezone.utc))
    return ThemeOut(id=theme.id, name=theme.name, light=json.loads(theme.light_json or "{}"), dark=json.loads(theme.dark_json or "{}"), published=theme.published, updated_at=theme.updated_at)


@app.get("/api/v1/theme", response_model=ThemeOut)
def public_theme(db: Session = Depends(get_db)):
    return theme_response(db.scalar(select(ThemeSetting).where(ThemeSetting.published.is_(True)).order_by(ThemeSetting.id.desc())))


@app.post("/api/v1/admin/theme", response_model=ThemeOut)
def save_theme(payload: ThemeIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    theme = db.scalar(select(ThemeSetting).order_by(ThemeSetting.id.desc()))
    if not theme:
        theme = ThemeSetting()
        db.add(theme)
    theme.name = payload.name
    theme.light_json = json.dumps(payload.light)
    theme.dark_json = json.dumps(payload.dark)
    theme.published = payload.published
    audit(db, user.id, "theme.saved", "theme_setting", str(theme.id or "draft"))
    db.commit()
    db.refresh(theme)
    return theme_response(theme)


@app.get("/api/v1/admin/dashboard", response_model=DashboardOut)
def dashboard(_: User = Depends(require_roles("super_admin", "administrator", "management")), db: Session = Depends(get_db)):
    customers = db.scalar(select(func.count(User.id)).where(User.role == "customer")) or 0
    active_customers = db.scalar(select(func.count(User.id)).where(User.role == "customer", User.is_active.is_(True))) or 0
    verified_customers = db.scalar(
        select(func.count(CustomerProfile.id)).join(User, CustomerProfile.user_id == User.id).where(User.role == "customer", CustomerProfile.kyc_status == "verified")
    ) or 0
    incomplete_onboarding = db.scalar(
        select(func.count(CustomerProfile.id)).join(User, CustomerProfile.user_id == User.id).where(User.role == "customer", CustomerProfile.onboarding_status != "submitted")
    ) or 0
    applications = db.scalar(select(func.count(LoanApplication.id))) or 0
    draft_applications = db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status == "draft")) or 0
    submitted_applications = db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status.in_(("submitted", "pending_approval")))) or 0
    approved_applications = db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status.in_(("approved", "offer_accepted", "disbursed")))) or 0
    rejected_applications = db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status == "rejected")) or 0
    active_loans = db.scalar(select(func.count(Loan.id)).where(Loan.status == "active")) or 0
    total_disbursements = db.scalar(select(func.coalesce(func.sum(Disbursement.amount), 0)).where(Disbursement.status == "confirmed")) or Decimal("0")
    total_repayments = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.status == "confirmed")) or Decimal("0")
    principal_outstanding = db.scalar(select(func.coalesce(func.sum(Loan.principal_outstanding), 0)).where(Loan.status != "settled")) or Decimal("0")
    interest_outstanding = db.scalar(select(func.coalesce(func.sum(Loan.interest_outstanding), 0)).where(Loan.status != "settled")) or Decimal("0")
    interest_income = db.scalar(select(func.coalesce(func.sum(Repayment.interest_allocated), 0)).where(Repayment.status == "confirmed")) or Decimal("0")
    pending_approvals = db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status.in_(APPROVAL_PENDING_STATUSES))) or 0
    overdue_loans = db.scalar(select(func.count(Loan.id)).where(Loan.status == "overdue")) or 0
    defaulted_loans = db.scalar(select(func.count(Loan.id)).where(Loan.status == "defaulted")) or 0
    new_customers = db.scalar(
        select(func.count(User.id)).where(User.role == "customer", User.created_at >= datetime.now(timezone.utc) - timedelta(days=30))
    ) or 0
    recent_transactions: list[AdminDashboardTransactionOut] = []
    for disbursement, customer in db.execute(
        select(Disbursement, User)
        .join(Loan, Loan.id == Disbursement.loan_id)
        .join(User, User.id == Loan.customer_id)
        .where(Disbursement.status == "confirmed")
        .order_by(Disbursement.confirmed_at.desc())
        .limit(10)
    ).all():
        recent_transactions.append(
            AdminDashboardTransactionOut(
                date=disbursement.confirmed_at,
                reference=disbursement.reference,
                customer=f"{customer.first_name} {customer.last_name}",
                title="Loan disbursement",
                amount=disbursement.amount,
                direction="credit",
                status="Successful",
            )
        )
    for repayment, customer in db.execute(
        select(Repayment, User)
        .join(Loan, Loan.id == Repayment.loan_id)
        .join(User, User.id == Loan.customer_id)
        .where(Repayment.status == "confirmed")
        .order_by(Repayment.received_at.desc())
        .limit(10)
    ).all():
        recent_transactions.append(
            AdminDashboardTransactionOut(
                date=repayment.received_at,
                reference=repayment.reference,
                customer=f"{customer.first_name} {customer.last_name}",
                title="Loan repayment",
                amount=repayment.amount,
                direction="debit",
                status="Successful",
            )
        )
    recent_transactions.sort(key=lambda transaction: transaction.date, reverse=True)
    return DashboardOut(
        customers=customers,
        active_customers=active_customers,
        inactive_customers=max(0, customers - active_customers),
        verified_customers=verified_customers,
        unverified_customers=max(0, customers - verified_customers),
        incomplete_onboarding=incomplete_onboarding,
        new_customers=new_customers,
        pending_kyc=db.scalar(select(func.count(CustomerProfile.id)).where(CustomerProfile.kyc_status == "pending")) or 0,
        applications=applications,
        draft_applications=draft_applications,
        submitted_applications=submitted_applications,
        approved_applications=approved_applications,
        rejected_applications=rejected_applications,
        pending_applications=db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status == "submitted")) or 0,
        published_products=db.scalar(select(func.count(LoanProduct.id)).where(LoanProduct.is_published.is_(True))) or 0,
        active_loans=active_loans,
        total_disbursements=money(total_disbursements),
        total_repayments=money(total_repayments),
        principal_outstanding=money(principal_outstanding),
        interest_outstanding=money(interest_outstanding),
        overdue_loans=overdue_loans,
        defaulted_loans=defaulted_loans,
        interest_income=money(interest_income),
        pending_approvals=pending_approvals,
        recent_transactions=recent_transactions[:10],
    )


@app.get("/api/v1/admin/reports/loan-summary", response_model=LoanSummaryReportOut)
def loan_summary_report(_: User = Depends(require_roles("super_admin", "administrator", "accountant", "management")), db: Session = Depends(get_db)):
    loans = list(db.scalars(select(Loan)))
    repayments_total = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0))) or Decimal("0")
    return LoanSummaryReportOut(
        as_of=date.today().isoformat(),
        active_loans=sum(loan.status == "active" for loan in loans),
        overdue_loans=sum(loan.status == "overdue" for loan in loans),
        settled_loans=sum(loan.status == "settled" for loan in loans),
        principal_outstanding=sum((loan.principal_outstanding for loan in loans), Decimal("0")),
        interest_outstanding=sum((loan.interest_outstanding for loan in loans), Decimal("0")),
        total_repayments=money(repayments_total),
    )


def _credit_assessment_stats(db: Session) -> dict[str, int]:
    return {
        "total": db.scalar(select(func.count(CreditAssessment.id))) or 0,
        "completed": db.scalar(select(func.count(CreditAssessment.id)).where(CreditAssessment.status == "completed")) or 0,
        "insufficient_information": db.scalar(select(func.count(CreditAssessment.id)).where(CreditAssessment.status == "insufficient_information")) or 0,
        "low_risk": db.scalar(select(func.count(CreditAssessment.id)).where(CreditAssessment.risk_level == "low")) or 0,
        "medium_risk": db.scalar(select(func.count(CreditAssessment.id)).where(CreditAssessment.risk_level == "medium")) or 0,
        "high_risk": db.scalar(select(func.count(CreditAssessment.id)).where(CreditAssessment.risk_level == "high")) or 0,
    }


@app.get("/api/v1/admin/credit-assessments")
def admin_credit_assessments(search: str = "", status_filter: str = "", risk_level: str = "", skip: int = 0, limit: int = 25, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.view")
    limit = max(1, min(limit, 100))
    query = select(CreditAssessment).order_by(CreditAssessment.created_at.desc())
    if status_filter:
        query = query.where(CreditAssessment.status == status_filter)
    if risk_level:
        query = query.where(CreditAssessment.risk_level == risk_level)
    assessments = list(db.scalars(query))
    if search.strip():
        term = search.strip().lower()
        filtered: list[CreditAssessment] = []
        for item in assessments:
            customer = db.get(User, item.customer_id)
            haystack = " ".join((item.reference, customer.email if customer else "", f"{customer.first_name} {customer.last_name}" if customer else "")).lower()
            if term in haystack:
                filtered.append(item)
        assessments = filtered
    total = len(assessments)
    return {"items": [assessment_payload(db, item) for item in assessments[skip:skip + limit]], "total": total, "stats": _credit_assessment_stats(db)}


@app.get("/api/v1/admin/credit-assessments/customers")
def admin_credit_assessment_customers(search: str = "", limit: int = 25, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.assess")
    limit = max(1, min(limit, 100))
    query = select(User).where(User.role == "customer", User.is_active.is_(True)).order_by(User.created_at.desc())
    term = search.strip().lower()
    matches = []
    for customer in db.scalars(query):
        profile = customer.profile or db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == customer.id))
        haystack = " ".join((f"{customer.first_name} {customer.last_name}", customer.email, customer.phone or "", profile.customer_reference if profile and profile.customer_reference else "")).lower()
        if term and term not in haystack:
            continue
        matches.append({
            "id": customer.id,
            "name": f"{customer.first_name} {customer.last_name}".strip(),
            "email": customer.email,
            "phone": customer.phone,
            "reference": profile.customer_reference if profile else None,
            "category": profile.employment_category if profile else None,
            "kyc_status": profile.kyc_status if profile else "pending",
        })
        if len(matches) >= limit:
            break
    return matches


@app.get("/api/v1/admin/credit-assessments/customers/{customer_id}/profile")
def admin_credit_assessment_customer_profile(customer_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.view_financial")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    audit(db, user.id, "credit_assessment.customer_profile_viewed", "user", str(customer.id), "credit assessment profile accessed")
    db.commit()
    profile = customer.profile or db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == customer.id))
    loans = list(db.scalars(select(Loan).where(Loan.customer_id == customer.id).order_by(Loan.disbursed_at.desc())))
    applications = list(db.scalars(select(LoanApplication).where(LoanApplication.applicant_id == customer.id).order_by(LoanApplication.created_at.desc())))
    return {
        "customer": {"id": customer.id, "name": f"{customer.first_name} {customer.last_name}".strip(), "email": customer.email, "phone": customer.phone, "reference": profile.customer_reference if profile else None},
        "profile": {"category": profile.employment_category if profile else None, "employer": profile.employer if profile else None, "business_name": profile.business_name if profile else None, "gross_monthly_salary": profile.gross_monthly_salary if profile else None, "net_monthly_salary": profile.net_monthly_salary if profile else None, "other_income": profile.other_income if profile else None, "financial_commitments": profile.financial_commitments if profile else None, "kyc_status": profile.kyc_status if profile else "pending"},
        "loans": [{"id": loan.id, "reference": loan.reference, "status": loan.status, "principal_outstanding": loan.principal_outstanding, "interest_outstanding": loan.interest_outstanding} for loan in loans],
        "applications": [{"id": item.id, "reference": item.reference, "product_id": item.product_id, "amount": item.amount, "term_months": item.term_months, "status": item.status} for item in applications],
    }


@app.get("/api/v1/admin/credit-assessments/{assessment_id}")
def admin_credit_assessment_detail(assessment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.view")
    assessment = db.get(CreditAssessment, assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Credit assessment not found")
    return assessment_payload(db, assessment)


@app.get("/api/v1/admin/credit-assessments/{assessment_id}/report")
def admin_credit_assessment_report(assessment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.report", "credit_assessment.view", any_permission=True)
    assessment = db.get(CreditAssessment, assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Credit assessment not found")
    return Response(content=render_credit_assessment_pdf(db, assessment), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{assessment.reference}.pdf"'})


@app.get("/api/v1/admin/loan-applications/{application_id}/credit-assessment")
def admin_application_credit_assessment(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.view", "applications.view", "loan_approvals.view", any_permission=True)
    if not db.get(LoanApplication, application_id):
        raise HTTPException(status_code=404, detail="Application not found")
    assessment = db.scalar(select(CreditAssessment).where(CreditAssessment.application_id == application_id).order_by(CreditAssessment.created_at.desc()))
    if not assessment:
        return None
    return assessment_payload(db, assessment)


@app.post("/api/v1/admin/credit-assessments/run")
def admin_run_credit_assessment(payload: CreditAssessmentRunIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.assess")
    customer = db.get(User, payload.customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    application = db.get(LoanApplication, payload.application_id) if payload.application_id else None
    if application and application.applicant_id != customer.id:
        raise HTTPException(status_code=422, detail="Application does not belong to this customer")
    product = db.get(LoanProduct, payload.product_id or (application.product_id if application else None))
    if payload.mode == "loan_specific" and not application and (not product or payload.proposed_amount is None or not (payload.proposed_term_months or payload.proposed_term_days)):
        raise HTTPException(status_code=422, detail="Loan-specific assessment requires a loan product, amount and duration")
    assessment = run_credit_assessment(db, customer, application=application, product=product, actor_id=user.id, mode=payload.mode, triggered_by="admin_request", proposed_amount=payload.proposed_amount, proposed_interest_rate=payload.proposed_interest_rate, proposed_term_months=payload.proposed_term_months, proposed_term_days=payload.proposed_term_days, repayment_frequency=payload.repayment_frequency)
    audit(db, user.id, "credit_assessment.run", "credit_assessment", str(assessment.id), f"mode={payload.mode};customer={customer.id};application={application.id if application else None}")
    db.commit()
    db.refresh(assessment)
    return assessment_payload(db, assessment)


@app.post("/api/v1/admin/credit-assessments/{assessment_id}/recalculate")
def admin_recalculate_credit_assessment(assessment_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.recalculate")
    previous = db.get(CreditAssessment, assessment_id)
    if not previous:
        raise HTTPException(status_code=404, detail="Credit assessment not found")
    customer = db.get(User, previous.customer_id)
    application = db.get(LoanApplication, previous.application_id) if previous.application_id else None
    product = db.get(LoanProduct, previous.product_id) if previous.product_id else (db.get(LoanProduct, application.product_id) if application else None)
    assessment = run_credit_assessment(db, customer, application=application, product=product, actor_id=user.id, mode=previous.mode, triggered_by="recalculated")
    audit(db, user.id, "credit_assessment.recalculated", "credit_assessment", str(assessment.id), f"previous={previous.id}")
    db.commit()
    db.refresh(assessment)
    return assessment_payload(db, assessment)


@app.post("/api/v1/admin/credit-assessments/{assessment_id}/review")
def review_credit_assessment(assessment_id: int, payload: CreditAssessmentReviewIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.review")
    assessment = db.get(CreditAssessment, assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Credit assessment not found")
    db.add(CreditAssessmentReview(assessment_id=assessment.id, reviewer_id=user.id, decision=payload.decision, reason=payload.reason, override=payload.override))
    audit(db, user.id, "credit_assessment.reviewed", "credit_assessment", str(assessment.id), f"decision={payload.decision};override={payload.override};reason={payload.reason}")
    db.commit()
    return assessment_payload(db, assessment)


@app.get("/api/v1/admin/credit-assessment/categories")
def admin_credit_assessment_categories(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.view")
    return [{"id": item.id, "code": item.code, "name": item.name, "description": item.description, "is_active": item.is_active, "requirements": json.loads(item.requirements_json or "{}") } for item in db.scalars(select(CreditAssessmentCategory).order_by(CreditAssessmentCategory.name))]


@app.post("/api/v1/admin/credit-assessment/categories", status_code=201)
def create_credit_assessment_category(payload: CreditAssessmentCategoryIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage_categories", "credit_assessment.manage", any_permission=True)
    if db.scalar(select(CreditAssessmentCategory.id).where(CreditAssessmentCategory.code == payload.code)):
        raise HTTPException(status_code=409, detail="A category with this code already exists")
    category = CreditAssessmentCategory(code=payload.code, name=payload.name.strip(), description=payload.description.strip(), is_active=payload.is_active, requirements_json=json.dumps(payload.requirements))
    db.add(category)
    db.flush()
    audit(db, user.id, "credit_assessment.category_created", "credit_assessment_category", str(category.id), payload.name.strip())
    db.commit()
    return {"id": category.id, "code": category.code, "name": category.name, "description": category.description, "is_active": category.is_active, "requirements": payload.requirements}


@app.patch("/api/v1/admin/credit-assessment/categories/{category_id}")
def update_credit_assessment_category(category_id: int, payload: CreditAssessmentCategoryIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage_categories", "credit_assessment.manage", any_permission=True)
    category = db.get(CreditAssessmentCategory, category_id)
    if not category:
        raise HTTPException(status_code=404, detail="Credit assessment category not found")
    duplicate = db.scalar(select(CreditAssessmentCategory.id).where(CreditAssessmentCategory.code == payload.code, CreditAssessmentCategory.id != category_id))
    if duplicate:
        raise HTTPException(status_code=409, detail="A category with this code already exists")
    category.code = payload.code
    category.name = payload.name.strip()
    category.description = payload.description.strip()
    category.is_active = payload.is_active
    category.requirements_json = json.dumps(payload.requirements)
    audit(db, user.id, "credit_assessment.category_updated", "credit_assessment_category", str(category.id), payload.name.strip())
    db.commit()
    return {"id": category.id, "code": category.code, "name": category.name, "description": category.description, "is_active": category.is_active, "requirements": payload.requirements}


@app.get("/api/v1/admin/credit-assessment/templates")
def admin_credit_assessment_templates(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.view")
    result = []
    for template in db.scalars(select(CreditAssessmentTemplate).order_by(CreditAssessmentTemplate.updated_at.desc())):
        assignments = list(db.scalars(select(CreditAssessmentTemplateAssignment).where(CreditAssessmentTemplateAssignment.template_id == template.id)))
        result.append({"id": template.id, "name": template.name, "description": template.description, "status": template.status, "version": template.version, "criteria": json.loads(template.criteria_json or "[]"), "risk_rules": json.loads(template.risk_rules_json or "[]"), "assessment_information": json.loads(template.assessment_information_json or "[]"), "supporting_documents": json.loads(template.supporting_documents_json or "[]"), "verification_requirements": json.loads(template.verification_requirements_json or "[]"), "eligibility_rules": json.loads(template.eligibility_rules_json or "[]"), "precautions": json.loads(template.precautions_json or "[]"), "assignments": [{"product_id": item.product_id, "category_id": item.category_id, "is_default": item.is_default} for item in assignments], "published_at": template.published_at, "updated_at": template.updated_at})
    return result


@app.post("/api/v1/admin/credit-assessment/templates", status_code=201)
def create_credit_assessment_template(payload: CreditAssessmentTemplateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage")
    template = CreditAssessmentTemplate(name=payload.name.strip(), description=payload.description.strip(), status="draft", version=1, criteria_json=json.dumps(payload.criteria), risk_rules_json=json.dumps(payload.risk_rules), assessment_information_json=json.dumps(payload.assessment_information), supporting_documents_json=json.dumps(payload.supporting_documents), verification_requirements_json=json.dumps(payload.verification_requirements), eligibility_rules_json=json.dumps(payload.eligibility_rules), precautions_json=json.dumps(payload.precautions), created_by_id=user.id)
    db.add(template)
    audit(db, user.id, "credit_assessment.template_created", "credit_assessment_template", None, payload.name.strip())
    db.commit()
    db.refresh(template)
    return {"id": template.id, "name": template.name, "status": template.status, "version": template.version}


@app.patch("/api/v1/admin/credit-assessment/templates/{template_id}")
def update_credit_assessment_template(template_id: int, payload: CreditAssessmentTemplateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage_templates", "credit_assessment.manage", any_permission=True)
    template = db.get(CreditAssessmentTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Credit assessment template not found")
    if template.status == "published":
        raise HTTPException(status_code=409, detail="Published templates are immutable; duplicate it to create a new version")
    if template.status == "archived":
        raise HTTPException(status_code=409, detail="Archived templates cannot be edited")
    template.name = payload.name.strip()
    template.description = payload.description.strip()
    template.criteria_json = json.dumps(payload.criteria)
    template.risk_rules_json = json.dumps(payload.risk_rules)
    template.assessment_information_json = json.dumps(payload.assessment_information)
    template.supporting_documents_json = json.dumps(payload.supporting_documents)
    template.verification_requirements_json = json.dumps(payload.verification_requirements)
    template.eligibility_rules_json = json.dumps(payload.eligibility_rules)
    template.precautions_json = json.dumps(payload.precautions)
    template.version += 1
    audit(db, user.id, "credit_assessment.template_updated", "credit_assessment_template", str(template.id), f"version={template.version}")
    db.commit()
    return {"id": template.id, "name": template.name, "status": template.status, "version": template.version}


@app.post("/api/v1/admin/credit-assessment/templates/{template_id}/duplicate", status_code=201)
def duplicate_credit_assessment_template(template_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage_templates", "credit_assessment.manage", any_permission=True)
    source = db.get(CreditAssessmentTemplate, template_id)
    if not source:
        raise HTTPException(status_code=404, detail="Credit assessment template not found")
    copy = CreditAssessmentTemplate(name=f"{source.name} (Copy)", description=source.description, status="draft", version=1, criteria_json=source.criteria_json, risk_rules_json=source.risk_rules_json, assessment_information_json=source.assessment_information_json, supporting_documents_json=source.supporting_documents_json, verification_requirements_json=source.verification_requirements_json, eligibility_rules_json=source.eligibility_rules_json, precautions_json=source.precautions_json, created_by_id=user.id)
    db.add(copy)
    db.flush()
    audit(db, user.id, "credit_assessment.template_duplicated", "credit_assessment_template", str(copy.id), f"source={source.id}")
    db.commit()
    return {"id": copy.id, "name": copy.name, "status": copy.status, "version": copy.version}


@app.post("/api/v1/admin/credit-assessment/templates/{template_id}/archive")
def archive_credit_assessment_template(template_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage_templates", "credit_assessment.manage", any_permission=True)
    template = db.get(CreditAssessmentTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Credit assessment template not found")
    template.status = "archived"
    template.archived_at = datetime.now(timezone.utc)
    audit(db, user.id, "credit_assessment.template_archived", "credit_assessment_template", str(template.id), "")
    db.commit()
    return {"id": template.id, "status": template.status}


@app.post("/api/v1/admin/credit-assessment/templates/{template_id}/unpublish")
def unpublish_credit_assessment_template(template_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage_templates", "credit_assessment.manage", any_permission=True)
    template = db.get(CreditAssessmentTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Credit assessment template not found")
    template.status = "draft"
    audit(db, user.id, "credit_assessment.template_unpublished", "credit_assessment_template", str(template.id), "")
    db.commit()
    return {"id": template.id, "status": template.status}


@app.post("/api/v1/admin/credit-assessment/templates/{template_id}/publish")
def publish_credit_assessment_template(template_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.publish", "credit_assessment.manage", any_permission=True)
    template = db.get(CreditAssessmentTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Credit assessment template not found")
    if not db.scalar(select(CreditAssessmentTemplateAssignment.id).where(CreditAssessmentTemplateAssignment.template_id == template.id)):
        raise HTTPException(status_code=409, detail="Assign the template to a product or customer category before publishing")
    criteria = json.loads(template.criteria_json or "[]")
    weights = [Decimal(str(item.get("weight"))) for item in criteria if item.get("weight") is not None]
    if weights and sum(weights) != Decimal("100"):
        raise HTTPException(status_code=422, detail="Scoring rule weights must total 100 before publication")
    template.status = "published"
    template.published_by_id = user.id
    template.published_at = datetime.now(timezone.utc)
    audit(db, user.id, "credit_assessment.template_published", "credit_assessment_template", str(template.id), f"version={template.version}")
    db.commit()
    return {"id": template.id, "status": template.status, "version": template.version}


@app.post("/api/v1/admin/credit-assessment/templates/{template_id}/assign")
def assign_credit_assessment_template(template_id: int, payload: CreditAssessmentAssignmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage_templates", "credit_assessment.manage", any_permission=True)
    template = db.get(CreditAssessmentTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Credit assessment template not found")
    db.query(CreditAssessmentTemplateAssignment).filter(CreditAssessmentTemplateAssignment.template_id == template.id).delete(synchronize_session=False)
    for product_id in payload.product_ids:
        if not db.get(LoanProduct, product_id):
            raise HTTPException(status_code=404, detail=f"Loan product {product_id} not found")
        is_default = product_id == payload.default_product_id
        if is_default:
            db.query(CreditAssessmentTemplateAssignment).filter(CreditAssessmentTemplateAssignment.product_id == product_id, CreditAssessmentTemplateAssignment.is_default.is_(True)).update({CreditAssessmentTemplateAssignment.is_default: False}, synchronize_session=False)
        db.add(CreditAssessmentTemplateAssignment(template_id=template.id, product_id=product_id, is_default=is_default, created_by_id=user.id))
    for category_id in payload.category_ids:
        if not db.get(CreditAssessmentCategory, category_id):
            raise HTTPException(status_code=404, detail=f"Category {category_id} not found")
        db.add(CreditAssessmentTemplateAssignment(template_id=template.id, category_id=category_id, is_default=False, created_by_id=user.id))
    audit(db, user.id, "credit_assessment.template_assigned", "credit_assessment_template", str(template.id), f"products={payload.product_ids};categories={payload.category_ids}")
    db.commit()
    return {"id": template.id, "assignments": payload.model_dump()}


def _credit_config_payload(item: CreditAssessmentPolicyConfig) -> dict:
    return {"id": item.id, "config_type": item.config_type, "name": item.name, "description": item.description, "status": item.status, "version": item.version, "payload": json.loads(item.payload_json or "{}"), "created_by_id": item.created_by_id, "published_by_id": item.published_by_id, "created_at": item.created_at, "updated_at": item.updated_at, "published_at": item.published_at}


@app.get("/api/v1/admin/credit-assessment/configurations")
def list_credit_assessment_configurations(config_type: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "credit_assessment.view")
    query = select(CreditAssessmentPolicyConfig).order_by(CreditAssessmentPolicyConfig.updated_at.desc())
    if config_type:
        query = query.where(CreditAssessmentPolicyConfig.config_type == config_type)
    return [_credit_config_payload(item) for item in db.scalars(query)]


@app.post("/api/v1/admin/credit-assessment/configurations", status_code=201)
def create_credit_assessment_configuration(payload: CreditAssessmentPolicyConfigIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage", "credit_assessment.manage_scoring", "credit_assessment.manage_risk", "credit_assessment.manage_verification", any_permission=True)
    item = CreditAssessmentPolicyConfig(config_type=payload.config_type, name=payload.name.strip(), description=payload.description.strip(), status="draft", version=1, payload_json=json.dumps(payload.payload), created_by_id=user.id)
    db.add(item)
    db.flush()
    audit(db, user.id, "credit_assessment.configuration_created", "credit_assessment_policy_config", str(item.id), f"type={item.config_type}")
    db.commit()
    db.refresh(item)
    return _credit_config_payload(item)


@app.patch("/api/v1/admin/credit-assessment/configurations/{config_id}")
def update_credit_assessment_configuration(config_id: int, payload: CreditAssessmentPolicyConfigIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage", "credit_assessment.manage_scoring", "credit_assessment.manage_risk", "credit_assessment.manage_verification", any_permission=True)
    item = db.get(CreditAssessmentPolicyConfig, config_id)
    if not item:
        raise HTTPException(status_code=404, detail="Credit assessment configuration not found")
    if item.status == "published":
        raise HTTPException(status_code=409, detail="Published configuration is immutable; create a new version")
    item.config_type = payload.config_type
    item.name = payload.name.strip()
    item.description = payload.description.strip()
    item.payload_json = json.dumps(payload.payload)
    item.version += 1
    audit(db, user.id, "credit_assessment.configuration_updated", "credit_assessment_policy_config", str(item.id), f"type={item.config_type};version={item.version}")
    db.commit()
    db.refresh(item)
    return _credit_config_payload(item)


@app.post("/api/v1/admin/credit-assessment/configurations/{config_id}/publish")
def publish_credit_assessment_configuration(config_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.publish", "credit_assessment.manage", any_permission=True)
    item = db.get(CreditAssessmentPolicyConfig, config_id)
    if not item:
        raise HTTPException(status_code=404, detail="Credit assessment configuration not found")
    payload = json.loads(item.payload_json or "{}")
    if item.config_type == "scoring_rule":
        if isinstance(payload.get("rules"), list):
            weights = [Decimal(str(rule.get("weight"))) for rule in payload["rules"] if rule.get("weight") is not None]
            if not weights or sum(weights) != Decimal("100"):
                raise HTTPException(status_code=422, detail="Scoring rule weights must total 100 before publication")
        weight = payload.get("weight")
        if payload.get("rules") is None and (weight is None or Decimal(str(weight)) <= 0):
            raise HTTPException(status_code=422, detail="A scoring rule must have a positive weight")
    if item.config_type == "risk_classification":
        minimum, maximum = payload.get("minimum_score"), payload.get("maximum_score")
        if minimum is None or maximum is None or Decimal(str(minimum)) > Decimal(str(maximum)):
            raise HTTPException(status_code=422, detail="Risk classification score range is invalid")
    item.status = "published"
    item.published_by_id = user.id
    item.published_at = datetime.now(timezone.utc)
    audit(db, user.id, "credit_assessment.configuration_published", "credit_assessment_policy_config", str(item.id), f"type={item.config_type};version={item.version}")
    db.commit()
    return _credit_config_payload(item)


@app.post("/api/v1/admin/credit-assessment/configurations/{config_id}/archive")
def archive_credit_assessment_configuration(config_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "credit_assessment.manage", "credit_assessment.manage_scoring", "credit_assessment.manage_risk", "credit_assessment.manage_verification", any_permission=True)
    item = db.get(CreditAssessmentPolicyConfig, config_id)
    if not item:
        raise HTTPException(status_code=404, detail="Credit assessment configuration not found")
    item.status = "archived"
    item.archived_at = datetime.now(timezone.utc)
    audit(db, user.id, "credit_assessment.configuration_archived", "credit_assessment_policy_config", str(item.id), "")
    db.commit()
    return _credit_config_payload(item)
