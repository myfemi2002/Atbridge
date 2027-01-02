from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import base64
import csv
import hashlib
from html import escape
import io
import json
import re
import secrets
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile, status
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, inspect, or_, select, text
from sqlalchemy.orm import Session

from .config import get_settings
from .accounting_controls import accounting_readiness, journal_integrity, trial_balance
from .db import Base, SessionLocal, engine, get_db
from .dependencies import current_session, current_user, has_permission, require_csrf, require_customer_directory_access, require_permissions, require_roles, user_permission_codes
from .finance import build_schedule, ledger_accounts, money, post_balanced_entry, quote
from .models import AccountingMapping, AccountingPeriod, AgentRemittance, AuditEvent, BankAccount, BankReference, BankStatementImport, BankStatementTransaction, CollectionAgentProfile, CollectionAssignment, CollateralReleaseRequest, ContactSubmission, CreditAssessment, CreditAssessmentCategory, CreditAssessmentPolicyConfig, CreditAssessmentReview, CreditAssessmentTemplate, CreditAssessmentTemplateAssignment, CustomerConsent, CustomerDocument, CustomerGuarantor, CustomerNextOfKin, CustomerProfile, Department, Disbursement, EmailDelivery, EmailProviderConfig, EmailWebhookEvent, EmployerRemittance, EmploymentCategory, InterestAdjustment, JournalEntry, JournalLine, KycExternalVerification, KycInformationRequest, KycRequirement, KycRequirementVersion, KycReview, KycReviewCheck, KycReviewHistory, LedgerAccount, Loan, LoanApplication, LoanApplicationCorrection, LoanApplicationDraft, LoanApplicationStatusHistory, LoanInstallment, LoanOffer, LoanOfferAcceptedDocument, LoanOfferAcceptance, LoanOfferDocument, LoanProduct, LoanProductConfiguration, LoanProductVersion, LoanSettlement, Notification, OfferLetterTemplate, OfferLetterTemplateProduct, OfferLetterTemplateVersion, OnboardingProgress, OnboardingSubmission, PasswordResetToken, Permission, PropertyFundingAllocation, PropertyPayment, PropertyPurchase, RecoveryActivity, RecoveryCase, RecoveryPromise, ReferenceLocalGovernment, ReferenceState, RefundRequest, Repayment, RepaymentAllocation, RepaymentImport, RepaymentImportRow, RepaymentReconciliation, RepaymentSetting, ReconciliationMatch, Role, RolePermission, SessionRecord, SettlementDocument, SettlementPolicy, SettlementQuotation, SettlementRequest, StaffProfile, ThemeSetting, UnappliedCredit, User, UserRole
from .privacy import encrypt_field, lookup_digest
from .offer_letters import generate_accepted_offer_document, generate_offer_document, render_offer_template_preview
from .offer_letter_templates import ALLOWED_VARIABLES, DEFAULT_MASTER_HTML, content_hash, html_to_text, sanitize_html
from .reference_data import BANKS, EMPLOYMENT_CATEGORIES, STATE_LGAS
from .schemas import AdminCustomerDetailOut, AdminCustomerDirectoryOut, AdminCustomerUpdateIn, AdminDashboardTransactionOut, AdminLoanApplicationOut, AdministratorCreateIn, AdministratorListOut, AdministratorStatusIn, AdminPasswordResetIn, ApplicationActionIn, AuditEventOut, ContactSubmissionIn, ContactSubmissionOut, CorrectionRequestIn, CustomerDashboardOut, CustomerDocumentOut, DashboardOut, DepartmentIn, DepartmentOut, DisbursementIn, DraftSaveIn, EmploymentStepIn, FinancialStepIn, ForgotPasswordIn, GuarantorIn, IdentityStepIn, InstallmentOut, InterestAdjustmentIn, InterestAdjustmentOut, KycAssignIn, KycCheckReviewIn, KycDecisionIn, KycDocumentReviewIn, KycInformationRequestIn, KycRequirementIn, KycRequirementOut, KycResubmitIn, KycReverifyIn, LoanApplicantSummaryOut, LoanApplicationAssignmentIn, LoanApplicationCorrectionIn, LoanApplicationDraftIn, LoanApplicationDraftOut, LoanApplicationIn, LoanApplicationOut, LoanApplicationStatusHistoryOut, LoanApplicationStatusIn, LoanCalculatorIn, LoanOut, LoanProductConfigurationIn, LoanProductIn, LoanProductManageIn, LoanProductManageOut, LoanProductOut, LoanProductVersionOut, LoanStatementOut, LoanSummaryReportOut, LoginIn, MeOut, NextOfKinIn, NotificationOut, OfferAcceptanceIn, OfferOut, OfferLetterTemplateAssignmentsIn, OfferLetterTemplateIn, OfferLetterTemplateOut, OfferLetterTemplatePreviewIn, OfferLetterTemplateUpdateIn, OnboardingStateOut, OnboardingSubmitIn, PermissionOut, PersonalStepIn, ProfileUpdateIn, QuoteOut, RepaymentIn, RepaymentOut, RegisterIn, ResetPasswordIn, ReviewDecisionIn, RoleAssignmentIn, RoleIn, RoleOut, StaffCreateIn, StaffCustomerCreateIn, StaffDetailOut, StatementEntryOut, ThemeIn, ThemeOut, UserOut, UserStatusIn
from .schemas import ApplicationInterestAdjustmentIn, CreditAssessmentAssignmentIn, CreditAssessmentCategoryIn, CreditAssessmentPolicyConfigIn, CreditAssessmentReviewIn, CreditAssessmentRunIn, CreditAssessmentTemplateIn, RecoveryActivityIn, RecoveryPromiseIn, RepaymentAllocationOut, RepaymentDashboardOut, RepaymentDashboardRowOut, RepaymentDetailOut, RepaymentLoanSearchOut, RepaymentRecordIn, RepaymentReversalIn, RepaymentVerificationIn, SettlementRequestIn, SettlementRequestOut, SettlementSummaryOut
from .security import hash_password, new_reset_token, new_session_values, token_digest, verify_password
from .credit_assessment import assessment_payload, render_credit_assessment_pdf, run_credit_assessment, seed_credit_reference_data
from .models import IdentityCaptureSession, Module, ModuleDependency, ModuleHistory
from .module_management import availability, ensure_module_enabled, module_snapshot, operational_for_portal, seed_modules, update_module
from .thrift import router as thrift_router
from .property import router as property_router
from .communication import router as communication_router
from .communication_service import ensure_communication_defaults
from .schemas import EmailProviderOut, EmailProvidersOut, EmailProvidersUpdateIn, EmailTestIn, EmailTestOut, ModuleAvailabilityOut, ModuleBulkUpdateIn, ModuleHistoryOut, ModuleOut, ModuleUpdateIn
from .email_service import PROVIDER_DEFINITIONS, EmailMessage, apply_webhook, ensure_email_provider_rows, provider_status, queue_email, send_test_email, verify_webhook_signature
from .email_templates import registration_welcome_email

settings = get_settings()
failed_logins: dict[str, tuple[int, datetime]] = {}
password_reset_requests: dict[str, tuple[int, datetime]] = {}


def _post_financial_entry(db: Session, **kwargs):
    """Translate posting-control failures into a safe client error and rollback."""
    try:
        return post_balanced_entry(db, **kwargs)
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc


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
    ("modules.manage", "Manage module availability", "administration"),
    ("email.providers.manage", "Manage transactional email providers", "administration"),
    ("communication.dashboard.view", "View communication dashboard", "communication"),
    ("communication.repayments.view", "View repayment reminder obligations", "communication"),
    ("communication.rules.view", "View communication rules", "communication"),
    ("communication.rules.manage", "Manage communication rules", "communication"),
    ("communication.templates.view", "View communication templates", "communication"),
    ("communication.templates.manage", "Edit communication templates", "communication"),
    ("communication.templates.publish", "Publish communication templates", "communication"),
    ("communication.providers.view", "View communication provider health", "communication"),
    ("communication.providers.manage", "Manage communication providers", "communication"),
    ("communication.send", "Send customer communications", "communication"),
    ("communication.history.view", "View communication history", "communication"),
    ("communication.reports.view", "View communication reports", "communication"),
    ("communication.worker.run", "Run communication delivery worker", "communication"),
    ("audit.view", "View security and audit history", "administration"),
    ("customers.view", "View customers", "customers"),
    ("customers.create", "Create customers", "customers"),
    ("customers.edit", "Edit customers", "customers"),
    ("customers.documents.review", "Review customer documents", "customers"),
    ("customers.onboarding.manage", "Manage customer onboarding", "customers"),
    ("customers.documents.capture", "Capture customer identity documents", "customers"),
    ("customers.documents.upload", "Upload customer identity documents", "customers"),
    ("customers.documents.view", "View customer documents", "customers"),
    ("customers.documents.replace", "Replace customer documents", "customers"),
    ("customers.activation.resend", "Resend customer activation links", "customers"),
    ("customers.verification.review", "Review customer verification", "customers"),
    ("kyc.dashboard.view", "View KYC dashboard", "kyc"),
    ("kyc.queue.view", "View KYC verification queue", "kyc"),
    ("kyc.customer.view", "View customer KYC review", "kyc"),
    ("kyc.review", "Review KYC checks", "kyc"),
    ("kyc.assign", "Assign KYC reviewers", "kyc"),
    ("kyc.documents.view", "View KYC documents", "kyc"),
    ("kyc.documents.upload", "Upload KYC documents", "kyc"),
    ("kyc.documents.download", "Download KYC documents", "kyc"),
    ("kyc.documents.verify", "Review KYC documents", "kyc"),
    ("kyc.documents.reject", "Reject KYC documents", "kyc"),
    ("kyc.identity.view_sensitive", "View sensitive KYC identity fields", "kyc"),
    ("kyc.request_information", "Request KYC information", "kyc"),
    ("kyc.approve", "Approve KYC", "kyc"),
    ("kyc.reject", "Reject KYC", "kyc"),
    ("kyc.reverify", "Initiate KYC reverification", "kyc"),
    ("kyc.configuration.view", "View KYC configuration", "kyc"),
    ("kyc.configuration.manage", "Manage KYC configuration", "kyc"),
    ("kyc.configuration.publish", "Publish KYC configuration", "kyc"),
    ("kyc.providers.manage", "Manage KYC providers", "kyc"),
    ("kyc.reports.view", "View KYC reports", "kyc"),
    ("kyc.reports.export", "Export KYC reports", "kyc"),
    ("kyc.audit.view", "View KYC audit history", "kyc"),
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
    ("repayments.record", "Record repayments", "repayments"),
    ("repayments.verify", "Verify repayments", "repayments"),
    ("repayments.reverse", "Reverse repayments", "repayments"),
    ("repayments.reconcile", "Reconcile repayments", "repayments"),
    ("repayments.export", "Export repayment reports", "repayments"),
    ("repayments.import", "Import bulk repayments", "repayments"),
    ("repayments.confirm_import", "Confirm bulk repayment imports", "repayments"),
    ("repayments.manage_agents", "Manage collection agents and assignments", "repayments"),
    ("repayments.record_remittance", "Record agent and employer remittances", "repayments"),
    ("repayments.verify_remittance", "Verify remittances", "repayments"),
    ("repayments.reconcile_funds", "Reconcile received funds", "repayments"),
    ("repayments.reports", "View collection reports", "repayments"),
    ("repayments.settings", "Manage repayment settings", "repayments"),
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
    ("loan_recovery.view", "View loan recovery", "loan_recovery"),
    ("loan_recovery.manage", "Manage loan recovery cases", "loan_recovery"),
    ("settled_loans.view", "View settled loans", "settled_loans"),
    ("settled_loans.requests.create", "Request early settlement", "settled_loans"),
    ("settled_loans.requests.review", "Review settlement requests", "settled_loans"),
    ("settled_loans.finalize", "Finalize loan settlements", "settled_loans"),
    ("settled_loans.documents.download", "Download settlement documents", "settled_loans"),
    ("settled_loans.reports.export", "Export settled loan reports", "settled_loans"),
    ("settled_loans.policy.manage", "Manage settlement policies", "settled_loans"),
    ("accounting.dashboard.view", "View accounting dashboard", "accounting"),
    ("accounting.accounts.view", "View chart of accounts", "accounting"),
    ("accounting.accounts.manage", "Manage chart of accounts", "accounting"),
    ("accounting.mappings.manage", "Manage accounting mappings", "accounting"),
    ("accounting.journals.view", "View general ledger journals", "accounting"),
    ("accounting.journals.create", "Create manual journals", "accounting"),
    ("accounting.journals.approve", "Approve manual journals", "accounting"),
    ("accounting.journals.post", "Post manual journals", "accounting"),
    ("accounting.journals.reverse", "Reverse posted journals", "accounting"),
    ("accounting.periods.manage", "Manage accounting periods", "accounting"),
    ("accounting.periods.close", "Close accounting periods", "accounting"),
    ("accounting.bank_accounts.manage", "Manage bank accounts", "accounting"),
    ("accounting.statements.import", "Import bank statements", "accounting"),
    ("accounting.reconciliation.view", "View financial reconciliation", "accounting"),
    ("accounting.reconciliation.match", "Match bank transactions", "accounting"),
    ("accounting.reconciliation.approve", "Approve reconciliation", "accounting"),
    ("accounting.reconciliation.correct", "Correct reconciliation", "accounting"),
    ("accounting.reports.view", "View financial reports", "accounting"),
    ("accounting.reports.export", "Export financial reports", "accounting"),
    ("accounting.audit.view", "View accounting audit history", "accounting"),
    ("thrift.view", "View thrift management", "thrift"),
    ("thrift.packages.view", "View thrift packages", "thrift"),
    ("thrift.packages.manage", "Manage thrift packages", "thrift"),
    ("thrift.groups.view", "View rotation groups", "thrift"),
    ("thrift.groups.manage", "Manage rotation groups and allocation", "thrift"),
    ("thrift.members.manage", "Manage thrift members", "thrift"),
    ("thrift.accounts.view", "View thrift accounts", "thrift"),
    ("thrift.enrol", "Enrol thrift members", "thrift"),
    ("thrift.contributions.view", "View thrift contributions", "thrift"),
    ("thrift.contributions.record", "Record thrift contributions", "thrift"),
    ("thrift.contributions.verify", "Verify thrift contributions", "thrift"),
    ("thrift.payouts.view", "View thrift payouts", "thrift"),
    ("thrift.payouts.approve", "Approve thrift payouts", "thrift"),
    ("thrift.payouts.confirm", "Confirm thrift payouts", "thrift"),
    ("thrift.reports.view", "View thrift reports", "thrift"),
    ("thrift.settings.manage", "Manage thrift settings", "thrift"),
    ("property.applications.review", "Review property applications", "property"),
    ("property.media.manage", "Manage property media", "property"),
    ("property.financing.manage", "Configure property financing", "property"),
    ("property.reports.view", "View property reports", "property"),
    ("property.payments.record", "Record property payments", "property"),
    ("property.payments.verify", "Verify property payments", "property"),
    ("property.documents.manage", "Manage property documents", "property"),
    ("property.handover.complete", "Complete property handover", "property"),
    ("property.sale.finalise", "Finalise property sale", "property"),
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
            "kyc_officer": ("KYC Officer", "Customer identity verification"),
            "approving_officer": ("Approving Officer", "Authorised approval workflow"),
            "accountant": ("Accountant", "Authorised financial operations"),
            "collection_agent": ("Collection Agent", "Assigned collection operations"),
            "branch_manager": ("Branch Manager", "Branch operational management"),
            "operations_officer": ("Operations Officer", "Operational administration"),
            "customer_service_officer": ("Customer Service Officer", "Customer support operations"),
            "loan_approver": ("Loan Approver", "Authorised loan approval workflow"),
            "finance_officer": ("Finance Officer", "Financial operations and reconciliation"),
            "collection_officer": ("Collection Officer", "Collection supervision and reporting"),
            "auditor": ("Auditor", "Read-only audit and reporting access"),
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
                allowed = [item for item in all_permissions if item.module in {"customers", "kyc", "staff", "administration", "communication", "loan_products", "applications", "loan_approvals", "loan_offers", "loan_disbursements", "credit_assessment", "active_loans", "interest_adjustments", "repayments", "loan_recovery", "settled_loans", "accounting", "thrift", "property"}]
            elif code == "management":
                allowed = [item for item in all_permissions if item.code.endswith(".view") or item.module in {"customers", "applications"}]
            elif code == "loan_officer":
                allowed = [item for item in all_permissions if item.module in {"customers", "applications", "loan_products"}]
            elif code == "credit_officer":
                allowed = [item for item in all_permissions if item.module in {"customers", "applications", "credit_assessment"}]
            elif code == "compliance_officer":
                allowed = [item for item in all_permissions if item.code in {"applications.view", "applications.review", "applications.request_correction"} or item.module in {"customers", "kyc"}]
            elif code == "kyc_officer":
                allowed = [item for item in all_permissions if item.module == "kyc" or item.code == "customers.view"]
            elif code == "approving_officer":
                allowed = [item for item in all_permissions if item.module in {"applications", "loan_approvals", "credit_assessment"}]
            elif code == "accountant":
                allowed = [item for item in all_permissions if item.module in {"loan_disbursements", "repayments", "active_loans", "settled_loans", "accounting"}]
            elif code == "recovery_officer":
                allowed = [item for item in all_permissions if item.module in {"applications", "loan_recovery", "repayments", "settled_loans"}]
            elif code == "collection_agent":
                allowed = [item for item in all_permissions if item.code in {
                    "collections.dashboard.view", "collections.customers.view", "collections.loans.view",
                    "collections.record", "collections.history.view", "collections.evidence.upload",
                    "collections.receipts.view", "collections.receipts.download", "collections.performance.view",
                    "collections.remittances.view", "collections.remittances.create", "collections.remittances.submit",
                    "loan_recovery.view",
                }]
            elif code == "collection_officer":
                allowed = [item for item in all_permissions if item.code.startswith("collections.")]
            elif code == "finance_officer":
                allowed = [item for item in all_permissions if item.module in {"repayments", "active_loans", "loan_disbursements", "accounting", "property"} or item.code in {"collections.remittances.view", "collections.remittances.verify", "collections.remittances.reject", "collections.remittances.reconcile", "collections.reports.view", "collections.reports.export"}]
            elif code == "auditor":
                allowed = [item for item in all_permissions if item.code.endswith(".view") or item.code in {"collections.history.view", "collections.receipts.view", "collections.reports.view"}]
            elif code in {"branch_manager", "operations_officer"}:
                allowed = [item for item in all_permissions if item.code.endswith(".view") or item.module in {"customers", "applications", "collections"}]
            elif code == "customer_service_officer":
                allowed = [item for item in all_permissions if item.module in {"customers", "applications"} or item.code in {"collections.customers.view", "collections.loans.view", "collections.history.view"}]
            elif code == "loan_approver":
                allowed = [item for item in all_permissions if item.module in {"applications", "loan_approvals", "credit_assessment"}]
            else:
                allowed = [item for item in all_permissions if item.module == "applications"]
            if code == "collection_agent":
                allowed_ids = {permission.id for permission in allowed}
                db.query(RolePermission).filter(RolePermission.role_id == role.id, ~RolePermission.permission_id.in_(allowed_ids)).delete(synchronize_session=False)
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


ONBOARDING_STAGE_LABELS = (
    "Account creation",
    "Personal information",
    "Employment or business information",
    "Financial information",
    "Identity and supporting documents",
    "Next of kin and guarantor",
    "Review and submission",
)


def _has_value(value: object | None) -> bool:
    return value is not None and str(value).strip() != ""


def onboarding_status_payload(db: Session, user: User) -> dict:
    """Return the authoritative, customer-facing onboarding/KYC state.

    The seven stages deliberately mirror the existing registration workflow.
    Stage requirements are based on the saved customer category and records;
    optional fields and irrelevant employment evidence do not block progress.
    """
    profile = user.profile
    account_status = "suspended" if profile and profile.onboarding_status == "suspended" else ("active" if user.is_active else "inactive")
    if not profile:
        return {
            "current_step": 1,
            "completion_percent": 0,
            "status": "draft",
            "onboarding_status": "not_started",
            "completed_steps": [],
            "incomplete_steps": [{"step": 1, "label": ONBOARDING_STAGE_LABELS[0]}],
            "next_required_step": 1,
            "missing_requirements": ["Account profile"],
            "onboarding_submitted": False,
            "kyc_status": "not_submitted",
            "account_status": account_status,
            "available_actions": ["complete_onboarding"],
            "correction_note": None,
            "submitted_at": None,
        }

    category = (profile.employment_category or "").lower()
    is_government = category in {"local_government", "state_government", "federal_government"}
    is_business = category in {"self_employed", "business_owner"}
    documents = list(db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == user.id)))
    document_types = {item.document_type for item in documents if item.status not in {"rejected", "expired"}}
    required_documents = {"government_id", "proof_of_address"}
    if is_government:
        required_documents.update({"staff_id", "payslip"})

    stage_missing: list[list[str]] = [[] for _ in ONBOARDING_STAGE_LABELS]
    if not all(_has_value(value) for value in (user.first_name, user.last_name, user.email, user.phone, profile.terms_accepted_at, profile.privacy_accepted_at)):
        stage_missing[0].append("Account details and consent")
    if not all(_has_value(value) for value in (profile.date_of_birth, profile.gender, profile.nationality, profile.address, profile.state, profile.local_government, profile.city)):
        stage_missing[1].append("Personal information")
    employment_values = [profile.employment_category, profile.employment_status]
    if is_government:
        employment_values.extend((profile.employer, profile.state_of_employment, profile.local_government_of_employment, profile.department, profile.staff_id, profile.job_designation, profile.employment_date))
    elif is_business:
        employment_values.extend((profile.business_name, profile.business_address, profile.business_duration_years, profile.employer))
    else:
        employment_values.extend((profile.employer, profile.job_designation, profile.employment_date))
    if not all(_has_value(value) for value in employment_values):
        stage_missing[2].append("Employment or business information")
    if not all(_has_value(value) for value in (profile.gross_monthly_salary, profile.net_monthly_salary, profile.bank_name, profile.bank_account_last4, profile.bank_account_holder_name)):
        stage_missing[3].append("Income and bank information")
    if not _has_value(profile.nin_last4) and not _has_value(profile.bvn_lookup_hash):
        stage_missing[4].append("NIN or BVN")
    missing_documents = sorted(required_documents - document_types)
    if missing_documents:
        stage_missing[4].extend(f"{item.replace('_', ' ').title()} document" for item in missing_documents)
    if not db.scalar(select(CustomerNextOfKin.id).where(CustomerNextOfKin.customer_id == user.id)):
        stage_missing[5].append("Next of kin information")

    submission = db.scalar(select(OnboardingSubmission).where(OnboardingSubmission.customer_id == user.id))
    stage_missing[6] = [] if submission else ["Review and submit onboarding"]
    completed = [not missing for missing in stage_missing]
    completed_count = sum(completed)
    completion_percent = int(round(completed_count / len(ONBOARDING_STAGE_LABELS) * 100))
    completed_steps = [{"step": index + 1, "label": label} for index, (label, is_done) in enumerate(zip(ONBOARDING_STAGE_LABELS, completed)) if is_done]
    incomplete_steps = [{"step": index + 1, "label": label} for index, (label, is_done) in enumerate(zip(ONBOARDING_STAGE_LABELS, completed)) if not is_done]
    next_step = next((item["step"] for item in incomplete_steps), None)
    missing_requirements = [item for missing in stage_missing for item in missing]
    review = db.scalar(select(KycReview).where(KycReview.customer_id == user.id))
    kyc_status = review.status if review else (profile.kyc_status if submission else "not_submitted")
    if kyc_status == "pending":
        kyc_status = "pending_review" if submission else "not_submitted"
    if submission:
        onboarding_status = "completed" if kyc_status == "verified" else "submitted"
    elif completed_count == len(ONBOARDING_STAGE_LABELS) - 1:
        onboarding_status = "ready_to_submit"
    else:
        onboarding_status = "in_progress"
    if kyc_status in {"additional_information", "reverification_required", "rejected"} and submission:
        available_actions = ["provide_required_information", "review_kyc"]
    elif submission:
        available_actions = ["review_kyc"]
    elif next_step == 7:
        available_actions = ["review_and_submit"]
    else:
        available_actions = ["complete_onboarding"]
    progress = db.scalar(select(OnboardingProgress).where(OnboardingProgress.customer_id == user.id))
    return {
        "current_step": profile.onboarding_stage or (next_step or 1),
        "completion_percent": completion_percent,
        "status": "submitted" if submission else "draft",
        "onboarding_status": onboarding_status,
        "completed_steps": completed_steps,
        "incomplete_steps": incomplete_steps,
        "next_required_step": next_step,
        "missing_requirements": missing_requirements,
        "onboarding_submitted": bool(submission),
        "kyc_status": kyc_status,
        "account_status": account_status,
        "available_actions": available_actions,
        "correction_note": progress.correction_note if progress else None,
        "submitted_at": submission.submitted_at if submission else None,
    }


def calculate_completion(db: Session, user: User) -> int:
    return onboarding_status_payload(db, user)["completion_percent"]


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


def ensure_repayment_schema() -> None:
    """Add repayment columns to an existing local smoke database.

    Fresh PostgreSQL deployments use the Alembic migration. The development
    server also supports an existing SQLite smoke database, so its additive
    columns are brought forward without dropping customer or loan records.
    """
    table_columns = {table: {column["name"] for column in inspect(engine).get_columns(table)} for table in ("loans", "loan_installments", "repayments") if table in inspect(engine).get_table_names()}
    additions = {
        "loans": {"repayment_frequency": "VARCHAR(20) NOT NULL DEFAULT 'monthly'"},
        "loan_installments": {"fee_due": "NUMERIC(14,2) NOT NULL DEFAULT 0", "penalty_due": "NUMERIC(14,2) NOT NULL DEFAULT 0", "fee_paid": "NUMERIC(14,2) NOT NULL DEFAULT 0", "penalty_paid": "NUMERIC(14,2) NOT NULL DEFAULT 0", "paid_at": "TIMESTAMP NULL"},
        "repayments": {
            "fee_allocated": "NUMERIC(14,2) NOT NULL DEFAULT 0", "penalty_allocated": "NUMERIC(14,2) NOT NULL DEFAULT 0", "unallocated_amount": "NUMERIC(14,2) NOT NULL DEFAULT 0", "payment_method": "VARCHAR(30) NOT NULL DEFAULT 'cash'", "payment_date": "VARCHAR(10) NOT NULL DEFAULT ''", "transaction_reference": "VARCHAR(120) NULL", "narration": "TEXT NOT NULL DEFAULT ''", "branch": "VARCHAR(120) NULL", "collection_agent_id": "INTEGER NULL", "verification_status": "VARCHAR(30) NOT NULL DEFAULT 'confirmed'", "verified_by_id": "INTEGER NULL", "verified_at": "TIMESTAMP NULL", "rejection_reason": "TEXT NULL", "receipt_reference": "VARCHAR(60) NULL", "reversed_at": "TIMESTAMP NULL", "reversal_reason": "TEXT NULL",
        },
    }
    with engine.begin() as connection:
        for table, columns in additions.items():
            existing = table_columns.get(table, set())
            for name, sql_type in columns.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"))


def ensure_thrift_schema() -> None:
    """Bring forward additive thrift columns for existing SQLite smoke databases.

    ``Base.metadata.create_all`` creates missing tables but does not alter an
    already-created table.  Local development databases can therefore predate
    a model field even though the thrift tables themselves are present.  Keep
    this repair additive and data-preserving; PostgreSQL installations should
    receive the same change through the Alembic migration.
    """
    if "thrift_packages" not in inspect(engine).get_table_names():
        return
    columns = {column["name"] for column in inspect(engine).get_columns("thrift_packages")}
    if "automatic_group_creation" in columns:
        return
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE thrift_packages ADD COLUMN automatic_group_creation BOOLEAN NOT NULL DEFAULT TRUE"))


def ensure_customer_document_schema() -> None:
    """Bring older local smoke databases forward without rewriting records."""
    tables = set(inspect(engine).get_table_names())
    additions = {
        "customer_documents": {
            "content": "BLOB",
            "document_side": "VARCHAR(12) NOT NULL DEFAULT 'single'",
            "submission_source": "VARCHAR(30) NOT NULL DEFAULT 'LEGACY_UNKNOWN'",
            "capture_session_id": "VARCHAR(64)",
            "captured_by_id": "INTEGER",
            "capture_timestamp": "TIMESTAMP",
        },
        "customer_profiles": {
            "registration_source": "VARCHAR(30) NOT NULL DEFAULT 'LEGACY_UNKNOWN'",
            "created_by_admin_id": "INTEGER",
            "updated_by_admin_id": "INTEGER",
        },
        "password_reset_tokens": {"purpose": "VARCHAR(30) NOT NULL DEFAULT 'password_reset'"},
    }
    with engine.begin() as connection:
        for table, columns_to_add in additions.items():
            if table not in tables:
                continue
            existing = {column["name"] for column in inspect(engine).get_columns(table)}
            for name, sql_type in columns_to_add.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    if settings.app_env == "development":
        Base.metadata.create_all(bind=engine)
        ensure_application_assignment_columns()
        ensure_repayment_schema()
        ensure_thrift_schema()
        ensure_customer_document_schema()
        seed_reference_data()
        seed_access_control()
        db = SessionLocal()
        try:
            ensure_email_provider_rows(db)
            ensure_communication_defaults(db)
        finally:
            db.close()
        db = SessionLocal()
        try:
            seed_modules(db)
        finally:
            db.close()
        db = SessionLocal()
        try:
            seed_credit_reference_data(db)
            db.commit()
        finally:
            db.close()
        seed_offer_letter_templates()
    yield


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_credentials=True, allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"], expose_headers=["X-CSRF-Token"])
app.include_router(thrift_router)
app.include_router(property_router)
app.include_router(communication_router)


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


def _queue_user_email(db: Session, user: User | None, event_key: str, subject: str, message: str, *, html_message: str | None = None, reply_to: str | None = None) -> None:
    if not user or not user.email:
        return
    safe_message = escape(message)
    queue_email(db, EmailMessage(to_email=user.email, to_name=f"{user.first_name} {user.last_name}".strip(), subject=subject, html=html_message or f"<p>{safe_message}</p>", text=message, event_key=event_key, reply_to=reply_to))


def _queue_repayment_receipt(db: Session, repayment: Repayment) -> None:
    loan = db.get(Loan, repayment.loan_id)
    customer = db.get(User, loan.customer_id) if loan else None
    if customer:
        _queue_user_email(db, customer, f"repayment-receipt:{repayment.id}", "Your Atbridge repayment receipt", f"Your repayment of NGN {repayment.amount:,.2f} was recorded. Receipt reference: {repayment.receipt_reference or repayment.reference}.")


def issue_session(response: Response, db: Session, user: User) -> None:
    token, csrf, expires = new_session_values()
    db.add(SessionRecord(user_id=user.id, token_hash=token_digest(token), csrf_token=csrf, expires_at=expires))
    db.commit()
    cookie_options = {
        "secure": settings.session_cookie_secure,
        "samesite": settings.session_cookie_samesite,
        "max_age": settings.session_ttl_hours * 3600,
        "path": "/",
    }
    response.set_cookie("atbridge_session", token, httponly=True, **cookie_options)
    response.set_cookie("atbridge_csrf", csrf, httponly=False, **cookie_options)
    response.headers["X-CSRF-Token"] = csrf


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


@app.get("/api/v1/admin/email/providers", response_model=EmailProvidersOut)
def admin_email_providers(user: User = Depends(require_permissions("email.providers.manage")), db: Session = Depends(get_db)):
    providers = provider_status(db, settings)
    active = next((item["code"] for item in providers if item["enabled"] and item["primary"]), None)
    return {"providers": providers, "active_provider": active, "sandbox": settings.app_env.lower() in {"development", "dev", "test", "testing"} and settings.email_local_sandbox}


@app.put("/api/v1/admin/email/providers", response_model=EmailProvidersOut)
def update_admin_email_providers(payload: EmailProvidersUpdateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_permissions("email.providers.manage")(user, db)
    ensure_email_provider_rows(db)
    known = {code for code, _name, _role, _priority in PROVIDER_DEFINITIONS}
    if {item.code for item in payload.providers} != known:
        raise HTTPException(status_code=422, detail="All supported email providers must be supplied")
    if sum(1 for item in payload.providers if item.primary) > 1:
        raise HTTPException(status_code=422, detail="Only one primary provider is allowed")
    requested = {item.code: item for item in payload.providers}
    statuses = {item["code"]: item for item in provider_status(db, settings)}
    for code, item in requested.items():
        if item.enabled and not statuses[code]["configured"]:
            raise HTTPException(status_code=422, detail=f"{statuses[code]['name']} is not configured on the server")
        if item.enabled and statuses[code]["status"] not in {"healthy", "sandbox"}:
            raise HTTPException(status_code=422, detail=f"{statuses[code]['name']} must pass a test email before it can be enabled")
    enabled = [item for item in payload.providers if item.enabled]
    if enabled and not any(item.primary for item in enabled):
        raise HTTPException(status_code=422, detail="Choose an enabled primary provider")
    if any(item.primary and not item.enabled for item in payload.providers):
        raise HTTPException(status_code=422, detail="The primary provider must be enabled")
    if settings.app_env.lower() in {"production", "prod"} and not enabled:
        raise HTTPException(status_code=409, detail="Production must retain at least one enabled email provider")
    rows = {row.provider_code: row for row in db.scalars(select(EmailProviderConfig)).all()}
    for code, item in requested.items():
        row = rows[code]
        row.enabled, row.priority, row.is_primary = item.enabled, item.priority, item.primary
        row.updated_by_id, row.updated_at = user.id, datetime.now(timezone.utc)
    audit(db, user.id, "email.providers.updated", "email_provider_config", details="Transactional email provider routing changed")
    db.commit()
    providers = provider_status(db, settings)
    return {"providers": providers, "active_provider": next((item["code"] for item in providers if item["enabled"] and item["primary"]), None), "sandbox": settings.app_env.lower() in {"development", "dev", "test", "testing"} and settings.email_local_sandbox}


@app.post("/api/v1/admin/email/test", response_model=EmailTestOut)
def admin_email_test(payload: EmailTestIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_permissions("email.providers.manage")(user, db)
    return send_test_email(db, payload.email, user.id, settings, payload.provider_code)


@app.post("/api/v1/webhooks/email/{provider}", status_code=204)
async def email_webhook(provider: str, request: Request, db: Session = Depends(get_db)):
    if provider not in {code for code, _name, _role, _priority in PROVIDER_DEFINITIONS}:
        raise HTTPException(status_code=404, detail="Email provider not found")
    body = await request.body()
    if not verify_webhook_signature(provider, body, request.headers.get("X-Webhook-Signature"), settings):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid webhook payload") from exc
    apply_webhook(db, provider, payload if isinstance(payload, dict) else {})
    db.commit()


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
        registration_source="SELF_REGISTERED",
        terms_version=payload.terms_version,
        privacy_version=payload.privacy_version,
        terms_accepted_at=now,
        privacy_accepted_at=now,
    )
    db.add(CustomerConsent(customer_id=user.id, consent_type="terms", version=payload.terms_version, accepted_at=now))
    db.add(CustomerConsent(customer_id=user.id, consent_type="privacy", version=payload.privacy_version, accepted_at=now))
    db.add(OnboardingProgress(customer_id=user.id, current_step=2, completion_percent=14, status="draft"))
    welcome_subject, welcome_html, welcome_text = registration_welcome_email(settings, user.first_name)
    _queue_user_email(db, user, f"account-created:{user.id}", welcome_subject, welcome_text, html_message=welcome_html, reply_to=settings.email_reply_to.strip() or None)
    audit(db, user.id, "customer.registered", "user", str(user.id))
    db.commit()
    db.refresh(user)
    issue_session(response, db, user)
    return user_payload(db, user)


def login_user(payload: LoginIn, response: Response, db: Session, staff_only: bool = False, customer_only: bool = False):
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
    if customer_only and user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    failed_logins.pop(key, None)
    audit(db, user.id, "auth.login", "user", str(user.id))
    db.commit()
    issue_session(response, db, user)
    return user_payload(db, user)


def allow_password_reset_request(key: str) -> bool:
    now = datetime.now(timezone.utc)
    attempts, window_started = password_reset_requests.get(key, (0, now))
    if (now - window_started).total_seconds() > 900:
        attempts, window_started = 0, now
    if attempts >= 3:
        return False
    password_reset_requests[key] = (attempts + 1, window_started)
    return True


@app.post("/api/v1/auth/login", response_model=MeOut)
def login(payload: LoginIn, response: Response, db: Session = Depends(get_db)):
    return login_user(payload, response, db, customer_only=True)


@app.post("/api/v1/auth/staff/login", response_model=MeOut)
def staff_login(payload: LoginIn, response: Response, db: Session = Depends(get_db)):
    return login_user(payload, response, db, staff_only=True)


@app.get("/api/v1/auth/csrf")
def csrf_token(response: Response, auth=Depends(current_session)):
    token = auth[0].csrf_token
    response.headers["X-CSRF-Token"] = token
    return {"csrf_token": token}


@app.post("/api/v1/auth/forgot-password", status_code=202)
def forgot_password(payload: ForgotPasswordIn, request: Request, db: Session = Depends(get_db)):
    request_host = request.client.host if request.client else "unknown"
    if not allow_password_reset_request(f"{request_host}:{payload.email.lower()}"):
        return {"message": "If an account matches, password recovery instructions will be sent."}
    user = db.scalar(select(User).where(User.email == payload.email.lower(), User.is_active.is_(True)))
    if user:
        token, expires = new_reset_token()
        db.add(PasswordResetToken(user_id=user.id, token_hash=token_digest(token), expires_at=expires, purpose="password_reset"))
        reset_url = f"{settings.email_public_base_url.rstrip('/')}/reset-password?token={token}"
        _queue_user_email(db, user, f"password-reset:{token_digest(token)}", "Reset your Atbridge Loan password", f"Use this link to reset your password: {reset_url}. It expires soon.", html_message=f"<p>Use the link below to reset your Atbridge Loan password.</p><p><a href=\"{escape(reset_url)}\">Reset password</a></p><p>This link expires soon.</p>")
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
    if record.purpose == "activation":
        user.must_change_password = False
    record.used_at = datetime.now(timezone.utc)
    for session in db.scalars(select(SessionRecord).where(SessionRecord.user_id == user.id, SessionRecord.revoked_at.is_(None))):
        session.revoked_at = datetime.now(timezone.utc)
    audit(db, user.id, "auth.activation_completed" if record.purpose == "activation" else "auth.password_reset_completed", "user", str(user.id))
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
    ensure_module_enabled(db, user, "customer-accounts", "customer")
    progress = ensure_onboarding_progress(db, user.id)
    onboarding = onboarding_status_payload(db, user)
    progress.completion_percent = onboarding["completion_percent"]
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
        "onboarding": onboarding,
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
    onboarding = onboarding_status_payload(db, user)
    progress.completion_percent = onboarding["completion_percent"]
    db.commit()
    documents = [CustomerDocumentOut.model_validate(item).model_dump(mode="json") for item in db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == user.id).order_by(CustomerDocument.created_at.desc()))]
    kin = db.scalar(select(CustomerNextOfKin).where(CustomerNextOfKin.customer_id == user.id))
    guarantors = list(db.scalars(select(CustomerGuarantor).where(CustomerGuarantor.customer_id == user.id).order_by(CustomerGuarantor.id)))
    submission = db.scalar(select(OnboardingSubmission).where(OnboardingSubmission.customer_id == user.id))
    return {
        "user": MeOut.model_validate(user).model_dump(mode="json"),
        "progress": onboarding,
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
    onboarding = onboarding_status_payload(db, user)
    progress.completion_percent = onboarding["completion_percent"]
    db.commit()
    return onboarding


@app.get("/api/v1/customer/onboarding/requirements")
def get_customer_onboarding_requirements(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer(user)
    onboarding = onboarding_status_payload(db, user)
    category = user.profile.employment_category if user.profile else None
    required_documents = ["government_id", "proof_of_address"]
    if category in {"local_government", "state_government", "federal_government"}:
        required_documents.extend(["staff_id", "payslip"])
    return {"required_documents": required_documents, "optional_documents": ["employment_letter", "passport_photo", "other"], "kyc_status": onboarding["kyc_status"], "onboarding_status": onboarding["onboarding_status"], "missing_requirements": onboarding["missing_requirements"]}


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
    profile.bvn_last4 = payload.bvn[-4:] if payload.bvn else None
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
    onboarding = onboarding_status_payload(db, user)
    blocking_steps = [item["label"] for item in onboarding["incomplete_steps"] if item["step"] <= 6]
    if blocking_steps:
        raise HTTPException(status_code=422, detail=f"Complete all mandatory onboarding sections before submitting: {', '.join(blocking_steps)}")
    required_documents = {"government_id", "proof_of_address"}
    if profile.employment_category in {"local_government", "state_government", "federal_government"}:
        required_documents.update({"staff_id", "payslip"})
    existing_types = {item.document_type for item in db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == user.id)) if item.status not in {"rejected", "expired"}}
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
    review = _kyc_review(db, user)
    _record_kyc_history(db, review, user, user.id, "submitted", review.status, "pending", "Customer submitted onboarding for KYC review", {"submission_reference": submission.reference})
    for reviewer in db.scalars(select(User).where(User.role.in_(["super_admin", "administrator", "compliance_officer", "kyc_officer"]), User.is_active.is_(True))):
        _notify_user(db, reviewer.id, f"kyc-submission-{submission.reference}", "New KYC submission", f"A customer submitted onboarding for verification: {profile.customer_reference or user.email}.")
    audit(db, user.id, "customer.onboarding.submitted", "onboarding_submission", submission.reference)
    db.commit()
    db.refresh(user)
    return onboarding_state(db, user)


@app.get("/api/v1/customer/kyc")
def customer_kyc_status(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer(user)
    ensure_module_enabled(db, user, "kyc", "customer")
    review = db.scalar(select(KycReview).where(KycReview.customer_id == user.id))
    if not review:
        onboarding = onboarding_status_payload(db, user)
        return {"status": onboarding["kyc_status"], "onboarding": onboarding, "review": None, "message": "Your KYC review will appear after onboarding is submitted."}
    payload = _kyc_customer_payload(db, user)
    db.commit()
    return payload


@app.post("/api/v1/customer/kyc/resubmit")
def customer_kyc_resubmit(payload: KycResubmitIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer(user)
    ensure_module_enabled(db, user, "kyc", "customer")
    review = db.scalar(select(KycReview).where(KycReview.customer_id == user.id))
    if not review:
        raise HTTPException(status_code=404, detail="There is no KYC review to resubmit")
    if review.status not in {"additional_information", "rejected", "reverification_required"}:
        raise HTTPException(status_code=409, detail="KYC resubmission is not currently required")
    previous = review.status
    profile = _ensure_kyc_profile(db, user)
    review.status = "pending"
    review.requested_information = None
    review.reviewed_at = None
    review.decision_reason = None
    review.resubmission_count += 1
    profile.kyc_status = "pending"
    progress = ensure_onboarding_progress(db, user.id)
    progress.status = "submitted"
    progress.correction_note = None
    for request in db.scalars(select(KycInformationRequest).where(KycInformationRequest.review_id == review.id, KycInformationRequest.status == "open")):
        request.status = "responded"
        request.response_note = payload.note.strip() or "Customer resubmitted the requested information."
        request.responded_at = datetime.now(timezone.utc)
    _record_kyc_history(db, review, user, user.id, "resubmitted", previous, "pending", payload.note.strip(), {"resubmission_count": review.resubmission_count})
    for reviewer in db.scalars(select(User).where(User.role.in_(["super_admin", "administrator", "compliance_officer", "kyc_officer"]), User.is_active.is_(True))):
        _notify_user(db, reviewer.id, f"kyc-resubmission-{review.id}-{review.resubmission_count}", "KYC resubmission received", f"Customer {user.profile.customer_reference or user.email} resubmitted requested verification information.")
    audit(db, user.id, "kyc.resubmitted", "kyc_review", str(review.id), payload.note.strip())
    db.commit()
    return _kyc_customer_payload(db, user)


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


IDENTITY_DOCUMENT_TYPES = {"government_id", "identity_document", "national_id", "passport", "drivers_license", "driver_licence", "pvc"}
IDENTITY_DOCUMENT_SIDES = {"single", "front", "back", "biodata"}


def _validate_document_upload(file: UploadFile, *, camera_only: bool = False) -> tuple[str, bytes]:
    allowed_types = {"image/jpeg", "image/png"} if camera_only else {"image/jpeg", "image/png", "application/pdf"}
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
    return safe_name, content


def _store_customer_document(db: Session, *, customer: User, actor: User, document_type: str, document_side: str, file: UploadFile, source: str, capture_session_id: str | None = None, camera_only: bool = False) -> CustomerDocument:
    normalized_type = document_type.strip().lower()
    normalized_side = document_side.strip().lower()
    if normalized_side not in IDENTITY_DOCUMENT_SIDES:
        raise HTTPException(status_code=422, detail="Invalid document side")
    safe_name, content = _validate_document_upload(file, camera_only=camera_only)
    storage_name = f"{secrets.token_urlsafe(24)}{Path(safe_name).suffix.lower()}"
    storage_dir = Path(settings.document_storage_path).resolve()
    storage_dir.mkdir(parents=True, exist_ok=True)
    (storage_dir / storage_name).write_bytes(content)
    previous = db.scalar(select(CustomerDocument).where(CustomerDocument.customer_id == customer.id, CustomerDocument.document_type == normalized_type, CustomerDocument.document_side == normalized_side).order_by(CustomerDocument.version.desc(), CustomerDocument.id.desc()))
    document = CustomerDocument(customer_id=customer.id, document_type=normalized_type, document_side=normalized_side, submission_source=source, capture_session_id=capture_session_id, captured_by_id=actor.id, capture_timestamp=datetime.now(timezone.utc), original_name=safe_name, storage_name=storage_name, content=content, mime_type=file.content_type or "application/octet-stream", size_bytes=len(content), uploaded_by_id=actor.id, version=(previous.version + 1 if previous else 1), supersedes_document_id=previous.id if previous else None)
    db.add(document)
    db.flush()
    if previous and previous.status in {"pending", "rejected", "replacement_requested"}:
        previous.status = "superseded"
    audit(db, actor.id, "customer.document_captured" if source.endswith("CAMERA") else "customer.document_uploaded", "customer_document", str(document.id), f"type={normalized_type}; side={normalized_side}; source={source}")
    return document


def _capture_session(db: Session, *, actor: User, customer: User, document_type: str, document_side: str, source: str) -> dict:
    if document_type.strip().lower() not in IDENTITY_DOCUMENT_TYPES:
        raise HTTPException(status_code=422, detail="Camera capture is available only for identity documents")
    side = document_side.strip().lower()
    if side not in IDENTITY_DOCUMENT_SIDES:
        raise HTTPException(status_code=422, detail="Invalid document side")
    raw_token = secrets.token_urlsafe(48)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    db.add(IdentityCaptureSession(token_hash=token_digest(raw_token), actor_id=actor.id, customer_id=customer.id, document_type=document_type.strip().lower(), document_side=side, source=source, expires_at=expires_at))
    db.flush()
    return {"session_token": raw_token, "expires_at": expires_at, "document_type": document_type.strip().lower(), "document_side": side, "source": source}


def _complete_capture(db: Session, *, actor: User, token: str, file: UploadFile) -> CustomerDocument:
    session = db.scalar(select(IdentityCaptureSession).where(IdentityCaptureSession.token_hash == token_digest(token)))
    expiry = session.expires_at.replace(tzinfo=timezone.utc) if session and session.expires_at.tzinfo is None else (session.expires_at if session else None)
    if not session or session.completed_at or not expiry or expiry <= datetime.now(timezone.utc) or session.actor_id != actor.id:
        raise HTTPException(status_code=400, detail="Capture session is invalid, expired, or already used")
    customer = db.get(User, session.customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    document = _store_customer_document(db, customer=customer, actor=actor, document_type=session.document_type, document_side=session.document_side, file=file, source=session.source, capture_session_id=session.token_hash, camera_only=True)
    session.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(document)
    return document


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
    normalized_type = document_type.strip()
    if normalized_type.lower() in IDENTITY_DOCUMENT_TYPES:
        raise HTTPException(status_code=403, detail="Identity documents must be captured with the live camera")
    document = _store_customer_document(db, customer=user, actor=user, document_type=normalized_type, document_side="single", file=file, source="CUSTOMER_FILE_UPLOAD")
    db.commit()
    db.refresh(document)
    return document


@app.post("/api/v1/customer/identity/capture-session")
def create_customer_identity_capture_session(document_type: str = Form(...), document_side: str = Form("single"), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    result = _capture_session(db, actor=user, customer=user, document_type=document_type, document_side=document_side, source="CUSTOMER_CAMERA")
    db.commit()
    return result


@app.post("/api/v1/customer/identity/capture", response_model=CustomerDocumentOut, status_code=201)
def capture_customer_identity_document(session_token: str = Form(...), file: UploadFile = File(...), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    return _complete_capture(db, actor=user, token=session_token, file=file)


@app.post("/api/v1/admin/customers/{customer_id}/identity/capture-session")
def create_admin_identity_capture_session(customer_id: int, document_type: str = Form(...), document_side: str = Form("single"), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    if not (has_permission(db, actor, "customers.documents.capture") or actor.role == "super_admin"):
        raise HTTPException(status_code=403, detail="Insufficient permission to capture identity documents")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    result = _capture_session(db, actor=actor, customer=customer, document_type=document_type, document_side=document_side, source="ADMIN_CAMERA")
    db.commit()
    return result


@app.post("/api/v1/admin/customers/{customer_id}/identity/capture", response_model=CustomerDocumentOut, status_code=201)
def capture_admin_identity_document(customer_id: int, session_token: str = Form(...), file: UploadFile = File(...), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    if not (has_permission(db, actor, "customers.documents.capture") or actor.role == "super_admin"):
        raise HTTPException(status_code=403, detail="Insufficient permission to capture identity documents")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    return _complete_capture(db, actor=actor, token=session_token, file=file)


@app.post("/api/v1/admin/customers/{customer_id}/identity/upload", response_model=CustomerDocumentOut, status_code=201)
def upload_admin_identity_document(customer_id: int, document_type: str = Form(...), document_side: str = Form("single"), file: UploadFile = File(...), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    if not (has_permission(db, actor, "customers.documents.upload") or actor.role == "super_admin"):
        raise HTTPException(status_code=403, detail="Insufficient permission to upload identity documents")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    if document_type.strip().lower() not in IDENTITY_DOCUMENT_TYPES:
        raise HTTPException(status_code=422, detail="This endpoint is for identity documents only")
    document = _store_customer_document(db, customer=customer, actor=actor, document_type=document_type, document_side=document_side, file=file, source="ADMIN_FILE_UPLOAD")
    db.commit()
    db.refresh(document)
    return document


@app.get("/api/v1/customers/me/documents/{document_id}")
def download_customer_document(document_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    document = db.get(CustomerDocument, document_id)
    if not document or (user.role == "customer" and document.customer_id != user.id):
        raise HTTPException(status_code=404, detail="Document not found")
    if user.role != "customer" and not (has_permission(db, user, "kyc.documents.view") or has_permission(db, user, "kyc.documents.download")):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    if user.role != "customer":
        customer = db.get(User, document.customer_id)
        if customer:
            _ensure_kyc_scope(user, customer, db)
    storage_root = Path(settings.document_storage_path).resolve()
    storage_path = (storage_root / document.storage_name).resolve()
    if storage_path.parent != storage_root:
        raise HTTPException(status_code=404, detail="Document content is unavailable")
    audit(db, user.id, "customer.document_accessed", "customer_document", str(document.id), f"type={document.document_type}")
    db.commit()
    if storage_path.is_file():
        return FileResponse(storage_path, media_type=document.mime_type, filename=document.original_name)
    if document.content:
        return Response(content=document.content, media_type=document.mime_type, headers={"Content-Disposition": f'inline; filename="{document.original_name}"'})
    raise HTTPException(status_code=404, detail="Document content is unavailable")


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
    ensure_module_enabled(db, user, "loan-products", "admin")
    return list(db.scalars(select(LoanProduct).order_by(LoanProduct.name)))


STAFF_ROLES = {"super_admin", "administrator", "branch_manager", "operations_officer", "customer_service_officer", "kyc_officer", "loan_officer", "credit_officer", "compliance_officer", "approving_officer", "loan_approver", "accountant", "finance_officer", "collection_officer", "collection_agent", "recovery_officer", "auditor", "management"}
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


def is_super_admin_account(db: Session, user: User) -> bool:
    if user.role == "super_admin":
        return True
    return bool(db.scalar(select(UserRole.id).join(Role, Role.id == UserRole.role_id).where(UserRole.user_id == user.id, Role.code == "super_admin")))


def ensure_staff_account_visible(actor: User, target: User, db: Session) -> None:
    if actor.role != "super_admin" and is_super_admin_account(db, target):
        raise HTTPException(status_code=404, detail="Administrator account not found")


@app.get("/api/v1/admin/users", response_model=list[UserOut])
def admin_users(user: User = Depends(require_roles("super_admin", "administrator")), db: Session = Depends(get_db)):
    users = list(db.scalars(select(User).where(User.role != "customer").order_by(User.created_at.desc())))
    if user.role != "super_admin":
        users = [item for item in users if not is_super_admin_account(db, item)]
    return users


@app.post("/api/v1/admin/users", response_model=UserOut, status_code=201)
def create_staff(payload: StaffCreateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    require_roles("super_admin", "administrator")(actor)
    if payload.role not in STAFF_ROLES:
        raise HTTPException(status_code=422, detail="Unsupported staff role")
    if payload.role == "super_admin" and actor.role != "super_admin":
        raise HTTPException(status_code=403, detail="Only a Super Administrator can create that role")
    email = payload.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    staff = User(email=email, password_hash=hash_password(payload.password), first_name=payload.first_name.strip(), last_name=payload.last_name.strip(), phone=payload.phone, role=payload.role, must_change_password=True)
    db.add(staff)
    db.flush()
    staff_profile = StaffProfile(user_id=staff.id, staff_reference=f"ATB-STF-{secrets.randbelow(1_000_000):06d}", branch=payload.branch.strip() if payload.branch else None, department_id=payload.department_id, job_designation=payload.job_designation)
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


def administrator_detail_payload(db: Session, user: User) -> dict:
    profile = db.scalar(select(StaffProfile).where(StaffProfile.user_id == user.id))
    assignments = list(db.scalars(select(UserRole).where(UserRole.user_id == user.id)))
    roles = [db.get(Role, assignment.role_id) for assignment in assignments]
    return {"user": user_payload(db, user), "profile": profile, "roles": [role_payload(db, role) for role in roles if role]}


def require_administrator_management(actor: User) -> None:
    if actor.role not in {"super_admin", "administrator"}:
        raise HTTPException(status_code=403, detail="Insufficient administrator-management permission")


@app.get("/api/v1/admin/administrators", response_model=AdministratorListOut)
def list_administrators(
    q: str = "",
    role: str = "",
    branch: str = "",
    status_filter: str = "all",
    skip: int = 0,
    limit: int = 25,
    user: User = Depends(require_permissions("staff.view")),
    db: Session = Depends(get_db),
):
    skip = max(skip, 0)
    limit = min(max(limit, 1), 100)
    query = select(User).where(User.role != "customer").order_by(User.created_at.desc())
    users = list(db.scalars(query))
    search = q.strip().casefold()
    filtered: list[User] = []
    for item in users:
        if user.role != "super_admin" and is_super_admin_account(db, item):
            continue
        profile = db.scalar(select(StaffProfile).where(StaffProfile.user_id == item.id))
        assignments = list(db.scalars(select(UserRole).where(UserRole.user_id == item.id)))
        role_codes = {role_item.code for assignment in assignments if (role_item := db.get(Role, assignment.role_id))}
        if item.role:
            role_codes.add(item.role)
        haystack = f"{item.first_name} {item.last_name} {item.email} {item.phone or ''}".casefold()
        if search and search not in haystack:
            continue
        if role and role not in role_codes:
            continue
        if branch and (not profile or (profile.branch or "").casefold() != branch.casefold()):
            continue
        profile_status = (profile.employment_status if profile else "active").casefold()
        if status_filter == "active" and not item.is_active:
            continue
        if status_filter == "inactive" and item.is_active:
            continue
        if status_filter == "suspended" and profile_status != "suspended":
            continue
        filtered.append(item)
    total = len(filtered)
    active = sum(1 for item in users if item.is_active)
    inactive = sum(1 for item in users if not item.is_active)
    suspended = sum(1 for item in users if (db.scalar(select(StaffProfile.employment_status).where(StaffProfile.user_id == item.id)) or "").casefold() == "suspended")
    return {"items": [administrator_detail_payload(db, item) for item in filtered[skip:skip + limit]], "total": total, "stats": {"total": len(users), "active": active, "inactive": inactive, "suspended": suspended}}


@app.post("/api/v1/admin/administrators", response_model=StaffDetailOut, status_code=201)
def create_administrator(payload: AdministratorCreateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    if not has_permission(db, actor, "staff.create"):
        raise HTTPException(status_code=403, detail="Insufficient administrator-management permission")
    parts = payload.full_name.strip().split()
    if len(parts) < 2:
        raise HTTPException(status_code=422, detail="Enter the administrator's full name")
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    selected_roles: list[Role] = []
    for role_id in set(payload.role_ids):
        role = db.get(Role, role_id)
        if not role or not role.is_active:
            raise HTTPException(status_code=404, detail="One or more selected roles were not found")
        if role.code == "super_admin" and actor.role != "super_admin":
            raise HTTPException(status_code=403, detail="Only a Super Administrator can assign that role")
        selected_roles.append(role)
    first_name, last_name = parts[0], " ".join(parts[1:])
    primary_role = selected_roles[0].code if selected_roles else "staff"
    staff = User(email=payload.email, password_hash=hash_password(payload.password), first_name=first_name, last_name=last_name, phone=normalize_phone(payload.phone), role=primary_role, must_change_password=True)
    db.add(staff)
    db.flush()
    db.add(StaffProfile(user_id=staff.id, staff_reference=f"ATB-STF-{secrets.randbelow(1_000_000):06d}", branch=payload.branch.strip() if payload.branch else None, employment_status="active"))
    for role in selected_roles:
        db.add(UserRole(user_id=staff.id, role_id=role.id, assigned_by_id=actor.id))
    audit(db, actor.id, "administrator.created", "user", str(staff.id), f"roles={[role.code for role in selected_roles]}; password_delivery=not_configured")
    db.commit()
    db.refresh(staff)
    return administrator_detail_payload(db, staff)


@app.post("/api/v1/admin/administrators/{user_id}/reset-password", response_model=UserOut)
def reset_administrator_password(user_id: int, payload: AdminPasswordResetIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    if not has_permission(db, actor, "staff.edit"):
        raise HTTPException(status_code=403, detail="Insufficient administrator-management permission")
    target = db.get(User, user_id)
    if not target or target.role == "customer":
        raise HTTPException(status_code=404, detail="Administrator account not found")
    ensure_staff_account_visible(actor, target, db)
    target.password_hash = hash_password(payload.password)
    target.must_change_password = True
    for session in db.scalars(select(SessionRecord).where(SessionRecord.user_id == target.id, SessionRecord.revoked_at.is_(None))):
        session.revoked_at = datetime.now(timezone.utc)
    audit(db, actor.id, "administrator.password_reset", "user", str(target.id), "Existing sessions revoked")
    db.commit()
    db.refresh(target)
    return user_payload(db, target)


@app.patch("/api/v1/admin/administrators/{user_id}/status", response_model=UserOut)
def update_administrator_status(user_id: int, payload: AdministratorStatusIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    if not has_permission(db, actor, "staff.edit"):
        raise HTTPException(status_code=403, detail="Insufficient permission to change administrator status")
    target = db.get(User, user_id)
    if not target or target.role == "customer":
        raise HTTPException(status_code=404, detail="Administrator account not found")
    ensure_staff_account_visible(actor, target, db)
    is_active = payload.status == "active"
    if target.id == actor.id and not is_active:
        raise HTTPException(status_code=409, detail="You cannot disable your own account")
    if target.role == "super_admin" and not is_active:
        active_super_admins = db.scalar(select(func.count(User.id)).where(User.role == "super_admin", User.is_active.is_(True))) or 0
        if active_super_admins <= 1:
            raise HTTPException(status_code=409, detail="The last active Super Administrator cannot be disabled")
    profile = db.scalar(select(StaffProfile).where(StaffProfile.user_id == target.id))
    if profile:
        profile.employment_status = payload.status
    target.is_active = is_active
    if not is_active:
        for session in db.scalars(select(SessionRecord).where(SessionRecord.user_id == target.id, SessionRecord.revoked_at.is_(None))):
            session.revoked_at = datetime.now(timezone.utc)
    audit(db, actor.id, f"administrator.{payload.status}", "user", str(target.id), payload.reason)
    db.commit()
    db.refresh(target)
    return user_payload(db, target)


@app.get("/api/v1/admin/administrators/{user_id}/activity", response_model=list[AuditEventOut])
def administrator_activity(user_id: int, user: User = Depends(require_permissions("staff.view")), db: Session = Depends(get_db)):
    target = db.get(User, user_id)
    if not target or target.role == "customer":
        raise HTTPException(status_code=404, detail="Administrator account not found")
    ensure_staff_account_visible(user, target, db)
    return list(db.scalars(select(AuditEvent).where(AuditEvent.entity_type == "user", AuditEvent.entity_id == str(user_id)).order_by(AuditEvent.created_at.desc()).limit(200)))


@app.get("/api/v1/admin/staff", response_model=list[StaffDetailOut])
def list_staff(user: User = Depends(require_roles("super_admin", "administrator", "management")), db: Session = Depends(get_db)):
    staff = list(db.scalars(select(User).where(User.role != "customer").order_by(User.created_at.desc())))
    if user.role != "super_admin":
        staff = [item for item in staff if not is_super_admin_account(db, item)]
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
    if not has_permission(db, actor, "staff.roles.assign"):
        raise HTTPException(status_code=403, detail="Insufficient permission to assign staff roles")
    target = db.get(User, staff_id)
    if not target or target.role == "customer":
        raise HTTPException(status_code=404, detail="Staff account not found")
    ensure_staff_account_visible(actor, target, db)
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
def list_permissions(user: User = Depends(require_permissions("roles.manage")), db: Session = Depends(get_db)):
    return list(db.scalars(select(Permission).order_by(Permission.module, Permission.name)))


@app.get("/api/v1/admin/roles", response_model=list[RoleOut])
def list_roles(user: User = Depends(require_permissions("roles.manage")), db: Session = Depends(get_db)):
    query = select(Role).order_by(Role.name)
    if user.role != "super_admin":
        query = query.where(Role.code != "super_admin")
    return [role_payload(db, role) for role in db.scalars(query)]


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
    if target.role == "super_admin" and not payload.is_active:
        active_super_admins = db.scalar(select(func.count(User.id)).where(User.role == "super_admin", User.is_active.is_(True))) or 0
        if active_super_admins <= 1:
            raise HTTPException(status_code=409, detail="The last active Super Administrator cannot be deactivated")
    target.is_active = payload.is_active
    if not payload.is_active:
        for session in db.scalars(select(SessionRecord).where(SessionRecord.user_id == target.id, SessionRecord.revoked_at.is_(None))):
            session.revoked_at = datetime.now(timezone.utc)
    action = "administrator.activated" if payload.is_active else "administrator.deactivated"
    audit(db, actor.id, action, "user", str(target.id), f"active={payload.is_active}; {payload.reason}")
    db.commit()
    db.refresh(target)
    return target


@app.get("/api/v1/admin/customers", response_model=list[AdminCustomerDirectoryOut])
def admin_customers(_: User = Depends(require_customer_directory_access()), db: Session = Depends(get_db)):
    customers = list(db.scalars(select(User).where(User.role == "customer").order_by(User.created_at.desc())))
    return [
        {
            **MeOut.model_validate(customer).model_dump(),
            "onboarding": onboarding_status_payload(db, customer),
        }
        for customer in customers
    ]


@app.get("/api/v1/admin/customers/incomplete-onboarding", response_model=list[AdminCustomerDirectoryOut])
def incomplete_admin_customers(q: str = "", branch: str = "", skip: int = 0, limit: int = 50, actor: User = Depends(require_customer_directory_access()), db: Session = Depends(get_db)):
    query = select(User).where(User.role == "customer").order_by(User.created_at.desc())
    customers = list(db.scalars(query))
    staff_branch = _kyc_staff_branch(db, actor)
    if staff_branch and actor.role not in {"super_admin", "administrator"}:
        customers = [item for item in customers if item.profile and item.profile.branch == staff_branch]
    if branch:
        customers = [item for item in customers if item.profile and (item.profile.branch or "").casefold() == branch.casefold()]
    if q.strip():
        needle = q.strip().casefold()
        customers = [item for item in customers if needle in f"{item.first_name} {item.last_name} {item.email} {(item.profile.customer_reference if item.profile else '')}".casefold()]
    customers = [item for item in customers if not onboarding_status_payload(db, item)["onboarding_submitted"]]
    return [{**MeOut.model_validate(item).model_dump(), "onboarding": onboarding_status_payload(db, item)} for item in customers[skip:skip + min(limit, 100)]]


DEFAULT_KYC_CHECKS = (
    ("identity_information", "Identity information", "Customer identity information reviewed"),
    ("profile_photo", "Profile photograph", "Profile photograph reviewed"),
    ("residential_address", "Residential address", "Supporting address evidence reviewed"),
    ("employment_information", "Employment or business information", "Employment or business information reviewed"),
    ("income_verification", "Income verification", "Income evidence reviewed"),
    ("bank_account_verification", "Bank account verification", "Bank account information reviewed"),
)


def _kyc_review(db: Session, customer: User) -> KycReview:
    review = db.scalar(select(KycReview).where(KycReview.customer_id == customer.id))
    profile_status = customer.profile.kyc_status if customer.profile else "pending"
    if not review:
        review = KycReview(customer_id=customer.id, status=profile_status or "pending", submitted_at=customer.created_at, branch_snapshot=customer.profile.branch if customer.profile else None, category_snapshot=customer.profile.employment_category if customer.profile else None)
        db.add(review)
        db.flush()
    elif profile_status and review.status != profile_status and review.status in {"pending", "verified", "rejected", "additional_information"}:
        review.status = profile_status
    existing = {check.requirement_code for check in db.scalars(select(KycReviewCheck).where(KycReviewCheck.review_id == review.id))}
    category = (customer.profile.employment_category if customer.profile else None) or "all"
    definitions = [{"code": code, "label": label, "description": description, "mandatory": True, "method": "manual_review", "version": 1, "evidence_required": False} for code, label, description in DEFAULT_KYC_CHECKS]
    configured = db.scalars(select(KycRequirement).where(KycRequirement.status == "active", KycRequirement.category_code.in_(["all", category]))).all()
    today = date.today().isoformat()
    for item in configured:
        if item.effective_from and today < item.effective_from:
            continue
        if item.effective_to and today > item.effective_to:
            continue
        if not any(definition["code"] == item.code for definition in definitions):
            definitions.append({"code": item.code, "label": item.name, "description": item.description, "mandatory": item.mandatory, "method": item.verification_method, "version": item.version, "evidence_required": bool(item.evidence_requirements_json and item.evidence_requirements_json != "[]")})
    if not review.requirement_snapshot_json or review.requirement_snapshot_json == "[]":
        review.requirement_snapshot_json = json.dumps(definitions)
    for definition in definitions:
        code = definition["code"]
        if code not in existing:
            db.add(KycReviewCheck(review_id=review.id, requirement_code=code, label=definition["label"], status="pending", mandatory=definition["mandatory"], verification_method=definition["method"], requirement_version=definition["version"], evidence_required=definition["evidence_required"]))
    db.flush()
    return review


def _record_kyc_history(db: Session, review: KycReview, customer: User, actor_id: int | None, action: str, from_status: str | None = None, to_status: str | None = None, reason: str = "", metadata: dict | None = None) -> None:
    db.add(KycReviewHistory(review_id=review.id, customer_id=customer.id, actor_id=actor_id, action=action, from_status=from_status, to_status=to_status, reason=reason, metadata_json=json.dumps(metadata or {})))


def _notify_user(db: Session, user_id: int, event_key: str, title: str, message: str) -> None:
    if db.scalar(select(Notification.id).where(Notification.user_id == user_id, Notification.event_key == event_key)):
        return
    notification = Notification(user_id=user_id, event_key=event_key, title=title, message=message)
    db.add(notification)
    _queue_user_email(db, db.get(User, user_id), f"notification:{event_key}", title, message)


def _require_kyc_action_access(actor: User, review: KycReview, db: Session, permission: str) -> None:
    require_permissions(permission)(actor, db)
    if review.assigned_reviewer_id and review.assigned_reviewer_id != actor.id and actor.role not in {"super_admin", "administrator", "compliance_officer"}:
        raise HTTPException(status_code=403, detail="This KYC review is assigned to another authorised reviewer")


def _ensure_kyc_profile(db: Session, customer: User) -> CustomerProfile:
    profile = customer.profile
    if profile is None:
        profile = CustomerProfile(user_id=customer.id, kyc_status="pending")
        db.add(profile)
        db.flush()
    return profile


def _kyc_staff_branch(db: Session, actor: User) -> str | None:
    staff = db.scalar(select(StaffProfile).where(StaffProfile.user_id == actor.id))
    return staff.branch if staff else None


def _ensure_kyc_scope(actor: User, customer: User, db: Session) -> None:
    if actor.role in {"super_admin", "administrator", "compliance_officer"}:
        return
    staff_branch = _kyc_staff_branch(db, actor)
    if staff_branch and customer.profile and customer.profile.branch != staff_branch:
        raise HTTPException(status_code=403, detail="This customer belongs to a branch outside your authorised scope")


def _expire_kyc_documents(documents: list[CustomerDocument]) -> bool:
    now = datetime.now(timezone.utc)
    changed = False
    for document in documents:
        if document.expires_at and document.expires_at.replace(tzinfo=timezone.utc) <= now and document.status in {"pending", "reviewed", "verified"}:
            document.status = "expired"
            changed = True
    return changed


def _kyc_status(db: Session, customer: User) -> str:
    review = db.scalar(select(KycReview).where(KycReview.customer_id == customer.id))
    return (review.status if review else (customer.profile.kyc_status if customer.profile else "pending")) or "pending"


def _kyc_customer_payload(db: Session, customer: User) -> dict:
    review = _kyc_review(db, customer)
    checks = list(db.scalars(select(KycReviewCheck).where(KycReviewCheck.review_id == review.id).order_by(KycReviewCheck.id)))
    documents = list(db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == customer.id).order_by(CustomerDocument.created_at.desc())))
    _expire_kyc_documents(documents)
    requests = list(db.scalars(select(KycInformationRequest).where(KycInformationRequest.review_id == review.id).order_by(KycInformationRequest.created_at.desc())))
    history = list(db.scalars(select(KycReviewHistory).where(KycReviewHistory.review_id == review.id).order_by(KycReviewHistory.created_at.desc()).limit(100)))
    external = list(db.scalars(select(KycExternalVerification).where(KycExternalVerification.review_id == review.id).order_by(KycExternalVerification.created_at.desc())))
    assigned_reviewer = db.get(User, review.assigned_reviewer_id) if review.assigned_reviewer_id else None
    required_checks = [check for check in checks if check.mandatory]
    completed = sum(1 for check in required_checks if check.status in {"completed", "not_applicable"})
    required = len(required_checks)
    return {
        "id": customer.id,
        "customer": {"id": customer.id, "name": " ".join(part for part in [customer.first_name, customer.profile.other_names if customer.profile else None, customer.last_name] if part).strip(), "email": customer.email, "phone": customer.phone, "reference": customer.profile.customer_reference if customer.profile else None},
        "category": customer.profile.employment_category if customer.profile else None,
        "branch": customer.profile.branch if customer.profile else None,
        "status": review.status,
        "assigned_reviewer": ({"id": assigned_reviewer.id, "name": f"{assigned_reviewer.first_name} {assigned_reviewer.last_name}".strip(), "email": assigned_reviewer.email, "role": assigned_reviewer.role} if assigned_reviewer else None),
        "submitted_at": review.submitted_at,
        "reviewed_at": review.reviewed_at,
        "requested_information": review.requested_information,
        "progress": {"completed": completed, "required": required, "percent": int((completed / required) * 100) if required else 0},
        "profile": {"customer_reference": customer.profile.customer_reference if customer.profile else None, "branch": customer.profile.branch if customer.profile else None, "date_of_birth": customer.profile.date_of_birth if customer.profile else None, "address": customer.profile.address if customer.profile else None, "state": customer.profile.state if customer.profile else None, "local_government": customer.profile.local_government if customer.profile else None, "nationality": customer.profile.nationality if customer.profile else None, "identity_type": customer.profile.identity_type if customer.profile else None, "nin_last4": customer.profile.nin_last4 if customer.profile else None, "bvn_last4": customer.profile.bvn_last4 if customer.profile else None, "employment_category": customer.profile.employment_category if customer.profile else None, "employer": customer.profile.employer if customer.profile else None, "business_name": customer.profile.business_name if customer.profile else None, "business_address": customer.profile.business_address if customer.profile else None, "gross_monthly_salary": customer.profile.gross_monthly_salary if customer.profile else None, "net_monthly_salary": customer.profile.net_monthly_salary if customer.profile else None, "bank_name": customer.profile.bank_name if customer.profile else None, "bank_account_last4": customer.profile.bank_account_last4 if customer.profile else None, "bank_account_holder_name": customer.profile.bank_account_holder_name if customer.profile else None, "kyc_status": customer.profile.kyc_status if customer.profile else "pending"},
        "checks": [{"id": check.id, "requirement_code": check.requirement_code, "label": check.label, "status": check.status, "mandatory": check.mandatory, "verification_method": check.verification_method, "evidence_required": check.evidence_required, "requirement_version": check.requirement_version, "evidence_note": check.evidence_note, "reviewed_by_id": check.reviewed_by_id, "reviewed_at": check.reviewed_at} for check in checks],
        "documents": [{"id": document.id, "document_type": document.document_type, "document_side": document.document_side, "submission_source": document.submission_source, "captured_by_id": document.captured_by_id, "capture_timestamp": document.capture_timestamp, "original_name": document.original_name, "mime_type": document.mime_type, "size_bytes": document.size_bytes, "status": document.status, "version": document.version, "supersedes_document_id": document.supersedes_document_id, "created_at": document.created_at, "reviewed_by_id": document.reviewed_by_id, "reviewed_at": document.reviewed_at, "review_comment": document.review_comment, "expires_at": document.expires_at} for document in documents],
        "information_requests": [{"id": item.id, "reason": item.reason, "status": item.status, "response_note": item.response_note, "created_at": item.created_at, "responded_at": item.responded_at} for item in requests],
        "history": [{"id": item.id, "action": item.action, "from_status": item.from_status, "to_status": item.to_status, "reason": item.reason, "metadata": json.loads(item.metadata_json or "{}"), "created_at": item.created_at, "actor_id": item.actor_id} for item in history],
        "external_verifications": [{"id": item.id, "provider_code": item.provider_code, "verification_type": item.verification_type, "status": item.status, "provider_reference": item.provider_reference, "result_summary": item.result_summary, "failure_reason": item.failure_reason, "created_at": item.created_at} for item in external],
    }


def _kyc_queue_payloads(db: Session, customers: list[User]) -> list[dict]:
    """Build the queue from bounded bulk reads; detailed review data stays on the detail route."""
    if not customers:
        return []
    customer_ids = [customer.id for customer in customers]
    reviews = list(db.scalars(select(KycReview).where(KycReview.customer_id.in_(customer_ids))))
    reviews_by_customer = {review.customer_id: review for review in reviews}
    submissions = list(db.scalars(select(OnboardingSubmission).where(OnboardingSubmission.customer_id.in_(customer_ids))))
    submissions_by_customer = {submission.customer_id: submission for submission in submissions}
    review_ids = [review.id for review in reviews]
    checks_by_review: dict[int, list[KycReviewCheck]] = {}
    if review_ids:
        for check in db.scalars(select(KycReviewCheck).where(KycReviewCheck.review_id.in_(review_ids))):
            checks_by_review.setdefault(check.review_id, []).append(check)
    documents_by_customer: dict[int, list[CustomerDocument]] = {}
    for document in db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id.in_(customer_ids)).order_by(CustomerDocument.created_at.desc())):
        documents_by_customer.setdefault(document.customer_id, []).append(document)
    reviewer_ids = {review.assigned_reviewer_id for review in reviews if review.assigned_reviewer_id}
    reviewers = {user.id: user for user in db.scalars(select(User).where(User.id.in_(reviewer_ids)))} if reviewer_ids else {}
    payloads = []
    for customer in customers:
        profile = customer.profile
        review = reviews_by_customer.get(customer.id)
        submission = submissions_by_customer.get(customer.id)
        profile_status = (profile.kyc_status if profile else None) or "not_submitted"
        terminal_profile_statuses = {"verified", "rejected", "additional_information", "reverification_required", "under_review"}
        checks = checks_by_review.get(review.id, []) if review else []
        documents = documents_by_customer.get(customer.id, [])
        required_checks = [check for check in checks if check.mandatory] or [None] * len(DEFAULT_KYC_CHECKS)
        completed = sum(1 for check in checks if check.mandatory and check.status in {"completed", "not_applicable"})
        assigned = reviewers.get(review.assigned_reviewer_id) if review and review.assigned_reviewer_id else None
        payloads.append({
            "id": customer.id,
            "customer": {"id": customer.id, "name": " ".join(part for part in [customer.first_name, profile.other_names if profile else None, customer.last_name] if part).strip(), "email": customer.email, "phone": customer.phone, "reference": profile.customer_reference if profile else None},
            "category": profile.employment_category if profile else None,
            "branch": profile.branch if profile else None,
            # Account-only records remain searchable for administration, but
            # use an explicit non-KYC status and can never be counted as
            # pending review without a submission or review record.
            "status": (review.status if review else (profile_status if submission or profile_status in terminal_profile_statuses else "not_submitted")) or "not_submitted",
            "assigned_reviewer": ({"id": assigned.id, "name": f"{assigned.first_name} {assigned.last_name}".strip(), "email": assigned.email, "role": assigned.role} if assigned else None),
            "submitted_at": review.submitted_at if review else (submission.submitted_at if submission else customer.created_at),
            "reviewed_at": review.reviewed_at if review else None,
            "requested_information": review.requested_information if review else None,
            "progress": {"completed": completed, "required": len(required_checks), "percent": int((completed / len(required_checks)) * 100) if required_checks else 0},
            "checks": [{"verification_method": check.verification_method} for check in checks],
            "documents": [{"id": document.id, "document_type": document.document_type, "original_name": document.original_name, "mime_type": document.mime_type, "size_bytes": document.size_bytes, "status": document.status, "version": document.version, "created_at": document.created_at} for document in documents],
        })
    return payloads


def _kyc_requirement_payload(requirement: KycRequirement) -> dict:
    return {"id": requirement.id, "code": requirement.code, "name": requirement.name, "description": requirement.description, "category_code": requirement.category_code, "requirement_type": requirement.requirement_type, "mandatory": requirement.mandatory, "accepted_document_types": json.loads(requirement.accepted_document_types_json or "[]"), "verification_method": requirement.verification_method, "status": requirement.status, "version": requirement.version, "applicable_product_ids": json.loads(requirement.applicable_product_ids_json or "[]"), "evidence_requirements": json.loads(requirement.evidence_requirements_json or "[]"), "validity_days": requirement.validity_days, "reverification_days": requirement.reverification_days, "effective_from": requirement.effective_from, "effective_to": requirement.effective_to, "published_by_id": requirement.published_by_id, "published_at": requirement.published_at, "created_by_id": requirement.created_by_id, "updated_by_id": requirement.updated_by_id, "created_at": requirement.created_at, "updated_at": requirement.updated_at}


@app.get("/api/v1/admin/kyc")
def admin_kyc_queue(q: str = "", status_filter: str = "all", category: str = "all", branch: str = "all", reviewer_id: int | None = None, date_from: str | None = None, date_to: str | None = None, missing_documents: bool = False, verification_method: str = "all", skip: int = 0, limit: int = 25, actor: User = Depends(require_permissions("kyc.queue.view", "customers.verification.review", any_permission=True)), db: Session = Depends(get_db)):
    ensure_module_enabled(db, actor, "kyc", "admin")
    limit = max(1, min(limit, 100)); skip = max(0, skip)
    query = select(User).where(User.role == "customer")
    staff_branch = _kyc_staff_branch(db, actor)
    effective_branch = staff_branch or (branch if branch != "all" else None)
    joined_profile = False
    if q.strip():
        needle = f"%{q.strip().lower()}%"
        query = query.join(CustomerProfile, CustomerProfile.user_id == User.id, isouter=True).where(or_(func.lower(User.first_name).like(needle), func.lower(User.last_name).like(needle), func.lower(User.first_name + " " + User.last_name).like(needle), func.lower(User.first_name + " " + func.coalesce(CustomerProfile.other_names, "") + " " + User.last_name).like(needle), func.lower(CustomerProfile.other_names).like(needle), func.lower(User.email).like(needle), func.lower(User.phone).like(needle), func.lower(CustomerProfile.customer_reference).like(needle)))
        joined_profile = True
    if category != "all":
        if not joined_profile: query = query.join(CustomerProfile, CustomerProfile.user_id == User.id, isouter=True); joined_profile = True
        query = query.where(CustomerProfile.employment_category == category)
    if effective_branch:
        if not joined_profile: query = query.join(CustomerProfile, CustomerProfile.user_id == User.id, isouter=True); joined_profile = True
        query = query.where(CustomerProfile.branch == effective_branch)
    customers = list(db.scalars(query.order_by(User.created_at.desc())).unique())
    all_rows = _kyc_queue_payloads(db, customers)
    rows = list(all_rows)
    if status_filter != "all": rows = [row for row in rows if row["status"] == status_filter]
    if reviewer_id is not None: rows = [row for row in rows if row["assigned_reviewer"] and row["assigned_reviewer"]["id"] == reviewer_id]
    if date_from: rows = [row for row in rows if row["submitted_at"] and row["submitted_at"].date().isoformat() >= date_from]
    if date_to: rows = [row for row in rows if row["submitted_at"] and row["submitted_at"].date().isoformat() <= date_to]
    if missing_documents: rows = [row for row in rows if any(document["status"] in {"pending", "rejected", "replacement_requested", "expired"} for document in row["documents"]) or not row["documents"]]
    if verification_method != "all": rows = [row for row in rows if any(check["verification_method"] == verification_method for check in row["checks"])]
    total = len(rows); page = rows[skip:skip + limit]
    statuses = [row["status"] for row in all_rows]
    summary = {"total": len(all_rows), "pending": statuses.count("pending"), "under_review": statuses.count("under_review"), "verified": statuses.count("verified"), "additional_information": statuses.count("additional_information"), "rejected": statuses.count("rejected"), "reverification_required": statuses.count("reverification_required")}
    return {"items": page, "total": total, "summary": summary}


@app.get("/api/v1/admin/kyc/summary")
def admin_kyc_summary(branch: str = "all", actor: User = Depends(require_permissions("kyc.queue.view", "kyc.dashboard.view", "customers.verification.review", any_permission=True)), db: Session = Depends(get_db)):
    ensure_module_enabled(db, actor, "kyc", "admin")
    staff_branch = _kyc_staff_branch(db, actor)
    effective_branch = staff_branch or (branch if branch != "all" else None)
    status_expression = func.coalesce(KycReview.status, CustomerProfile.kyc_status, "pending")
    status_query = (
        select(status_expression, func.count(User.id))
        .select_from(User)
        .outerjoin(KycReview, KycReview.customer_id == User.id)
        .outerjoin(OnboardingSubmission, OnboardingSubmission.customer_id == User.id)
        .outerjoin(CustomerProfile, CustomerProfile.user_id == User.id)
        .where(
            User.role == "customer",
            or_(KycReview.id.is_not(None), OnboardingSubmission.id.is_not(None), CustomerProfile.kyc_status.in_(("verified", "rejected", "additional_information", "reverification_required", "under_review"))),
        )
    )
    total_query = (
        select(func.count(User.id))
        .select_from(User)
        .outerjoin(KycReview, KycReview.customer_id == User.id)
        .outerjoin(OnboardingSubmission, OnboardingSubmission.customer_id == User.id)
        .outerjoin(CustomerProfile, CustomerProfile.user_id == User.id)
        .where(
            User.role == "customer",
            or_(KycReview.id.is_not(None), OnboardingSubmission.id.is_not(None), CustomerProfile.kyc_status.in_(("verified", "rejected", "additional_information", "reverification_required", "under_review"))),
        )
    )
    if effective_branch:
        status_query = status_query.where(CustomerProfile.branch == effective_branch)
        total_query = total_query.join(CustomerProfile, CustomerProfile.user_id == User.id).where(CustomerProfile.branch == effective_branch)
    summary = {"total": db.scalar(total_query) or 0, "pending": 0, "under_review": 0, "verified": 0, "additional_information": 0, "rejected": 0, "reverification_required": 0}
    for status, count in db.execute(status_query.group_by(status_expression)).all():
        if status in summary:
            summary[status] = count
    return summary


@app.get("/api/v1/admin/kyc/reviewers")
def admin_kyc_reviewers(actor: User = Depends(require_permissions("kyc.assign")), db: Session = Depends(get_db)):
    ensure_module_enabled(db, actor, "kyc", "admin")
    query = select(User).where(User.role != "customer", User.is_active.is_(True)).order_by(User.first_name, User.last_name)
    staff_branch = _kyc_staff_branch(db, actor)
    reviewers = list(db.scalars(query))
    if staff_branch and actor.role not in {"super_admin", "administrator", "compliance_officer"}:
        reviewers = [user for user in reviewers if _kyc_staff_branch(db, user) == staff_branch]
    return [{"id": user.id, "name": f"{user.first_name} {user.last_name}".strip(), "email": user.email, "role": user.role} for user in reviewers if has_permission(db, user, "kyc.review")]


@app.get("/api/v1/admin/kyc/reports")
def admin_kyc_reports(status_filter: str = "all", category: str = "all", branch: str = "all", reviewer_id: int | None = None, date_from: str | None = None, date_to: str | None = None, actor: User = Depends(require_permissions("kyc.reports.view")), db: Session = Depends(get_db)):
    ensure_module_enabled(db, actor, "kyc", "admin")
    result = admin_kyc_queue(status_filter=status_filter, category=category, branch=branch, reviewer_id=reviewer_id, date_from=date_from, date_to=date_to, skip=0, limit=100, actor=actor, db=db)
    rows = result["items"]
    category_counts: dict[str, int] = {}
    branch_counts: dict[str, int] = {}
    for row in rows:
        category_name = row.get("category") or "Uncategorized"
        branch_name = row.get("branch") or "Unassigned"
        category_counts[category_name] = category_counts.get(category_name, 0) + 1
        branch_counts[branch_name] = branch_counts.get(branch_name, 0) + 1
    return {"summary": result["summary"], "total": result["total"], "by_category": category_counts, "by_branch": branch_counts, "items": rows}


@app.get("/api/v1/admin/kyc/reports/export")
def export_kyc_report(status_filter: str = "all", category: str = "all", branch: str = "all", reviewer_id: int | None = None, date_from: str | None = None, date_to: str | None = None, actor: User = Depends(require_permissions("kyc.reports.export")), db: Session = Depends(get_db)):
    result = admin_kyc_queue(status_filter=status_filter, category=category, branch=branch, reviewer_id=reviewer_id, date_from=date_from, date_to=date_to, skip=0, limit=100, actor=actor, db=db)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Customer", "Reference", "Category", "Branch", "Status", "Submitted", "Progress", "Assigned reviewer"])
    for row in result["items"]:
        writer.writerow([row["customer"]["name"], row["customer"].get("reference") or "", row.get("category") or "", row.get("branch") or "Unassigned", row["status"], row.get("submitted_at") or "", f'{row["progress"]["percent"]}%', (row.get("assigned_reviewer") or {}).get("name", "Unassigned")])
    audit(db, actor.id, "kyc.report_exported", "kyc_report", None, f"rows={len(result['items'])}")
    db.commit()
    return Response(content=output.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=atbridge-kyc-report.csv"})


@app.get("/api/v1/admin/kyc/{customer_id}/history")
def admin_kyc_history(customer_id: int, actor: User = Depends(require_permissions("kyc.audit.view")), db: Session = Depends(get_db)):
    ensure_module_enabled(db, actor, "kyc", "admin")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer": raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    review = db.scalar(select(KycReview).where(KycReview.customer_id == customer_id))
    if not review: return []
    return [{"id": item.id, "action": item.action, "from_status": item.from_status, "to_status": item.to_status, "reason": item.reason, "metadata": json.loads(item.metadata_json or "{}"), "created_at": item.created_at, "actor_id": item.actor_id} for item in db.scalars(select(KycReviewHistory).where(KycReviewHistory.review_id == review.id).order_by(KycReviewHistory.created_at.desc()))]


@app.get("/api/v1/admin/kyc/configuration", response_model=list[KycRequirementOut])
def list_kyc_requirements(_: User = Depends(require_permissions("kyc.configuration.view")), db: Session = Depends(get_db)):
    requirements = list(db.scalars(select(KycRequirement).order_by(KycRequirement.category_code, KycRequirement.name)))
    return [_kyc_requirement_payload(item) for item in requirements]


@app.get("/api/v1/admin/kyc/configuration/{requirement_id}/versions")
def list_kyc_requirement_versions(requirement_id: int, _: User = Depends(require_permissions("kyc.configuration.view")), db: Session = Depends(get_db)):
    ensure_module_enabled(db, _, "kyc", "admin")
    requirement = db.get(KycRequirement, requirement_id)
    if not requirement:
        raise HTTPException(status_code=404, detail="KYC requirement not found")
    return [
        {"id": item.id, "version": item.version, "snapshot": json.loads(item.snapshot_json or "{}"), "changed_by_id": item.changed_by_id, "created_at": item.created_at}
        for item in db.scalars(select(KycRequirementVersion).where(KycRequirementVersion.requirement_id == requirement_id).order_by(KycRequirementVersion.version.desc(), KycRequirementVersion.id.desc()))
    ]


@app.get("/api/v1/admin/kyc/{customer_id}")
def admin_kyc_review(customer_id: int, _: User = Depends(require_permissions("kyc.customer.view", "customers.verification.review", any_permission=True)), db: Session = Depends(get_db)):
    ensure_module_enabled(db, _, "kyc", "admin")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer": raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(_, customer, db)
    payload = _kyc_customer_payload(db, customer)
    db.commit()
    return payload


@app.post("/api/v1/admin/kyc/{customer_id}/assign")
def assign_kyc_reviewer(customer_id: int, payload: KycAssignIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth; require_permissions("kyc.assign")(actor, db)
    ensure_module_enabled(db, actor, "kyc", "admin")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer": raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    reviewer = db.get(User, payload.reviewer_id) if payload.reviewer_id else None
    if payload.reviewer_id and (not reviewer or reviewer.role == "customer" or not reviewer.is_active): raise HTTPException(status_code=422, detail="Reviewer must be an active staff account")
    if reviewer and not has_permission(db, reviewer, "kyc.review"):
        raise HTTPException(status_code=422, detail="Reviewer does not have KYC review permission")
    review = _kyc_review(db, customer)
    previous = review.status
    review.assigned_reviewer_id = reviewer.id if reviewer else None
    review.status = "under_review" if reviewer and review.status == "pending" else review.status
    _record_kyc_history(db, review, customer, actor.id, "reviewer_assigned", previous, review.status, "Reviewer assignment changed", {"reviewer_id": review.assigned_reviewer_id})
    if reviewer:
        _notify_user(db, reviewer.id, f"kyc-assigned-{review.id}", "KYC review assigned", f"A KYC review has been assigned to customer {customer.profile.customer_reference if customer.profile else customer.email}.")
    audit(db, actor.id, "kyc.reviewer_assigned", "kyc_review", str(review.id), f"reviewer_id={review.assigned_reviewer_id}")
    db.commit(); return _kyc_customer_payload(db, customer)


@app.patch("/api/v1/admin/kyc/{customer_id}/checks/{check_id}")
def review_kyc_check(customer_id: int, check_id: int, payload: KycCheckReviewIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    ensure_module_enabled(db, actor, "kyc", "admin")
    customer = db.get(User, customer_id); review = db.scalar(select(KycReview).where(KycReview.customer_id == customer_id)); check = db.get(KycReviewCheck, check_id)
    if not customer or customer.role != "customer" or not review or not check or check.review_id != review.id: raise HTTPException(status_code=404, detail="KYC check not found")
    _ensure_kyc_scope(actor, customer, db)
    _require_kyc_action_access(actor, review, db, "kyc.review")
    if payload.status == "completed" and check.verification_method not in {"manual_review", "manual_verification", "manual_independent"}:
        verification = db.scalar(select(KycExternalVerification).where(KycExternalVerification.review_id == review.id, KycExternalVerification.check_id == check.id, KycExternalVerification.status == "verified"))
        if not verification:
            raise HTTPException(status_code=409, detail="This check requires a configured external verification result")
    previous = check.status
    check.status = payload.status; check.evidence_note = payload.evidence_note.strip() or None; check.reviewed_by_id = actor.id; check.reviewed_at = datetime.now(timezone.utc)
    if review.status == "pending": review.status = "under_review"
    _record_kyc_history(db, review, customer, actor.id, "check_reviewed", review.status, review.status, payload.evidence_note.strip(), {"check_id": check.id, "from_status": previous, "to_status": payload.status})
    audit(db, actor.id, "kyc.check_reviewed", "kyc_review_check", str(check.id), f"status={check.status}")
    db.commit(); return _kyc_customer_payload(db, customer)


@app.post("/api/v1/admin/kyc/{customer_id}/request-information")
def request_kyc_information(customer_id: int, payload: KycInformationRequestIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    ensure_module_enabled(db, actor, "kyc", "admin")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer": raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    profile = _ensure_kyc_profile(db, customer)
    review = _kyc_review(db, customer)
    _require_kyc_action_access(actor, review, db, "kyc.request_information")
    previous = review.status
    review.status = "additional_information"; review.requested_information = payload.reason.strip(); review.reviewed_at = datetime.now(timezone.utc); profile.kyc_status = "additional_information"
    request = KycInformationRequest(review_id=review.id, customer_id=customer.id, requested_by_id=actor.id, reason=payload.reason.strip())
    db.add(request)
    _record_kyc_history(db, review, customer, actor.id, "information_requested", previous, review.status, payload.reason.strip(), {"request_id": request.id})
    _notify_user(db, customer.id, f"kyc-information-request-{review.id}-{datetime.now(timezone.utc).timestamp()}", "Additional KYC information required", payload.reason.strip())
    audit(db, actor.id, "kyc.information_requested", "kyc_review", str(review.id), payload.reason.strip())
    db.commit(); return _kyc_customer_payload(db, customer)


@app.post("/api/v1/admin/kyc/{customer_id}/decision")
def decide_kyc_review(customer_id: int, payload: KycDecisionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    ensure_module_enabled(db, actor, "kyc", "admin")
    required_permission = "kyc.approve" if payload.status == "verified" else "kyc.reject" if payload.status == "rejected" else "kyc.review"
    require_permissions(required_permission)(actor, db)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer": raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    review = _kyc_review(db, customer)
    _require_kyc_action_access(actor, review, db, required_permission)
    if payload.status == "verified":
        checks = list(db.scalars(select(KycReviewCheck).where(KycReviewCheck.review_id == review.id)))
        if any(check.mandatory and check.status not in {"completed", "not_applicable"} for check in checks): raise HTTPException(status_code=409, detail="Complete all required KYC checks before approval")
        documents = list(db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == customer.id)))
        _expire_kyc_documents(documents)
        if any(document.status == "expired" for document in documents):
            raise HTTPException(status_code=409, detail="An approved KYC document has expired; start reverification or obtain a replacement before approval")
        if any(check.mandatory and check.evidence_required for check in checks) and not any(document.status in {"reviewed", "verified"} for document in documents):
            raise HTTPException(status_code=409, detail="At least one supporting document must be reviewed before approval")
    profile = _ensure_kyc_profile(db, customer)
    previous = review.status
    review.status = payload.status; review.decision_reason = payload.reason.strip(); review.reviewed_at = datetime.now(timezone.utc); review.decision_by_id = actor.id; profile.kyc_status = payload.status
    _record_kyc_history(db, review, customer, actor.id, "decision", previous, payload.status, payload.reason.strip())
    _notify_user(db, customer.id, f"kyc-decision-{review.id}-{payload.status}", f"KYC {payload.status.replace('_', ' ')}", payload.reason.strip())
    audit(db, actor.id, f"kyc.{payload.status}", "kyc_review", str(review.id), payload.reason.strip())
    db.commit(); return _kyc_customer_payload(db, customer)


@app.post("/api/v1/admin/kyc/{customer_id}/reverify")
def reverify_kyc_customer(customer_id: int, payload: KycReverifyIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    ensure_module_enabled(db, actor, "kyc", "admin")
    require_permissions("kyc.reverify")(actor, db)
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    review = _kyc_review(db, customer)
    profile = _ensure_kyc_profile(db, customer)
    previous = review.status
    now = datetime.now(timezone.utc)
    documents = list(db.scalars(select(CustomerDocument).where(CustomerDocument.customer_id == customer.id)))
    _expire_kyc_documents(documents)
    review.status = "reverification_required"
    review.requested_information = payload.reason.strip()
    review.decision_reason = None
    review.decision_by_id = None
    review.reviewed_at = None
    review.submitted_at = now
    review.resubmission_count += 1
    profile.kyc_status = "reverification_required"
    for check in db.scalars(select(KycReviewCheck).where(KycReviewCheck.review_id == review.id)):
        check.status = "pending"
        check.evidence_note = None
        check.reviewed_by_id = None
        check.reviewed_at = None
    _record_kyc_history(db, review, customer, actor.id, "reverification_requested", previous, review.status, payload.reason.strip(), {"resubmission_count": review.resubmission_count})
    _notify_user(db, customer.id, f"kyc-reverification-{review.id}-{review.resubmission_count}", "KYC reverification required", payload.reason.strip())
    audit(db, actor.id, "kyc.reverification_requested", "kyc_review", str(review.id), payload.reason.strip())
    db.commit()
    return _kyc_customer_payload(db, customer)


@app.patch("/api/v1/admin/kyc/documents/{document_id}")
def review_kyc_document(document_id: int, payload: KycDocumentReviewIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    ensure_module_enabled(db, actor, "kyc", "admin")
    require_permissions("kyc.documents.reject" if payload.status in {"rejected", "replacement_requested"} else "kyc.documents.verify")(actor, db)
    document = db.get(CustomerDocument, document_id)
    if not document: raise HTTPException(status_code=404, detail="Document not found")
    if payload.status in {"rejected", "replacement_requested"} and not payload.reason.strip(): raise HTTPException(status_code=422, detail="A reason is required")
    customer = db.get(User, document.customer_id)
    if customer:
        _ensure_kyc_scope(actor, customer, db)
        review = _kyc_review(db, customer)
        _require_kyc_action_access(actor, review, db, "kyc.documents.reject" if payload.status in {"rejected", "replacement_requested"} else "kyc.documents.verify")
        document.status = payload.status; document.reviewed_by_id = actor.id; document.reviewed_at = datetime.now(timezone.utc); document.review_comment = payload.reason.strip() or None; document.expires_at = payload.expires_at
        _record_kyc_history(db, review, customer, actor.id, "document_reviewed", review.status, review.status, payload.reason.strip(), {"document_id": document.id, "status": payload.status})
        if payload.status in {"rejected", "replacement_requested"}:
            _notify_user(db, customer.id, f"kyc-document-{document.id}-{payload.status}", "KYC document action required", payload.reason.strip())
    audit(db, actor.id, "kyc.document_reviewed", "customer_document", str(document.id), f"status={payload.status}")
    db.commit(); return document


@app.post("/api/v1/admin/kyc/configuration", response_model=KycRequirementOut, status_code=201)
def create_kyc_requirement(payload: KycRequirementIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth; require_permissions("kyc.configuration.publish" if payload.status == "active" else "kyc.configuration.manage")(actor, db)
    ensure_module_enabled(db, actor, "kyc", "admin")
    if db.scalar(select(KycRequirement.id).where(KycRequirement.code == payload.code)): raise HTTPException(status_code=409, detail="Requirement code already exists")
    now = datetime.now(timezone.utc)
    requirement = KycRequirement(code=payload.code, name=payload.name.strip(), description=payload.description.strip(), category_code=payload.category_code.strip(), requirement_type=payload.requirement_type, mandatory=payload.mandatory, accepted_document_types_json=json.dumps(payload.accepted_document_types), verification_method=payload.verification_method, status=payload.status, applicable_product_ids_json=json.dumps(payload.applicable_product_ids), evidence_requirements_json=json.dumps(payload.evidence_requirements), validity_days=payload.validity_days, reverification_days=payload.reverification_days, effective_from=payload.effective_from, effective_to=payload.effective_to, published_by_id=actor.id if payload.status == "active" else None, published_at=now if payload.status == "active" else None, created_by_id=actor.id, updated_by_id=actor.id, created_at=now, updated_at=now)
    db.add(requirement); db.flush()
    db.add(KycRequirementVersion(requirement_id=requirement.id, version=requirement.version, snapshot_json=json.dumps(_kyc_requirement_payload(requirement), default=str), changed_by_id=actor.id, created_at=now))
    audit(db, actor.id, "kyc.requirement_created", "kyc_requirement", str(requirement.id)); db.commit(); db.refresh(requirement); return _kyc_requirement_payload(requirement)


@app.patch("/api/v1/admin/kyc/configuration/{requirement_id}", response_model=KycRequirementOut)
def update_kyc_requirement(requirement_id: int, payload: KycRequirementIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth; require_permissions("kyc.configuration.publish" if payload.status == "active" else "kyc.configuration.manage")(actor, db); requirement = db.get(KycRequirement, requirement_id)
    ensure_module_enabled(db, actor, "kyc", "admin")
    if not requirement: raise HTTPException(status_code=404, detail="KYC requirement not found")
    for field in ("code", "name", "description", "category_code", "requirement_type", "mandatory", "verification_method", "status", "validity_days", "reverification_days", "effective_from", "effective_to"): setattr(requirement, field, getattr(payload, field) if not isinstance(getattr(payload, field), str) else getattr(payload, field).strip())
    requirement.accepted_document_types_json = json.dumps(payload.accepted_document_types); requirement.applicable_product_ids_json = json.dumps(payload.applicable_product_ids); requirement.evidence_requirements_json = json.dumps(payload.evidence_requirements); requirement.version += 1; requirement.updated_by_id = actor.id
    if payload.status == "active":
        requirement.published_by_id = actor.id
        requirement.published_at = datetime.now(timezone.utc)
    db.add(KycRequirementVersion(requirement_id=requirement.id, version=requirement.version, snapshot_json=json.dumps({"code": requirement.code, "name": requirement.name, "description": requirement.description, "category_code": requirement.category_code, "requirement_type": requirement.requirement_type, "mandatory": requirement.mandatory, "accepted_document_types": payload.accepted_document_types, "applicable_product_ids": payload.applicable_product_ids, "evidence_requirements": payload.evidence_requirements, "validity_days": payload.validity_days, "reverification_days": payload.reverification_days, "effective_from": payload.effective_from, "effective_to": payload.effective_to, "verification_method": requirement.verification_method, "status": requirement.status}, default=str), changed_by_id=actor.id, created_at=datetime.now(timezone.utc)))
    audit(db, actor.id, "kyc.requirement_updated", "kyc_requirement", str(requirement.id), f"version={requirement.version}"); db.commit(); db.refresh(requirement); return _kyc_requirement_payload(requirement)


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
                "profile_completion": state["progress"]["completion_percent"],
            "kyc_status": state["progress"]["kyc_status"],
        },
        "deletion_eligibility": dependencies,
    }


@app.get("/api/v1/admin/customers/{customer_id}", response_model=AdminCustomerDetailOut)
def get_admin_customer(customer_id: int, auth_user: User = Depends(require_customer_directory_access()), db: Session = Depends(get_db)):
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
    if actor.role != "super_admin" and not has_permission(db, actor, "customers.create"):
        raise HTTPException(status_code=403, detail="Insufficient permission to create customers")
    email = payload.email.strip().lower()
    phone = normalize_phone(payload.phone)
    if db.scalar(select(User.id).where(User.email == email)) or db.scalar(select(User.id).where(User.phone == phone)):
        raise HTTPException(status_code=409, detail="A customer with those contact details already exists")
    temporary_password = secrets.token_urlsafe(32)
    customer = User(email=email, password_hash=hash_password(temporary_password), first_name=payload.first_name.strip(), last_name=payload.last_name.strip(), phone=phone, role="customer", must_change_password=True)
    db.add(customer)
    db.flush()
    customer.profile = CustomerProfile(customer_reference=new_customer_reference(db), branch=payload.branch.strip() if payload.branch else None, employment_category=payload.employment_category.strip() if payload.employment_category else None, registration_source="ADMIN_ASSISTED", created_by_admin_id=actor.id, updated_by_admin_id=actor.id, terms_version="staff-assisted-2026-01", privacy_version="2026-01", terms_accepted_at=datetime.now(timezone.utc), privacy_accepted_at=datetime.now(timezone.utc))
    db.add(OnboardingProgress(customer_id=customer.id, current_step=1, completion_percent=0, status="draft"))
    db.add(CustomerConsent(customer_id=customer.id, consent_type="staff_customer_authorization", version="2026-01"))
    activation_token, activation_expires = new_reset_token()
    db.add(PasswordResetToken(user_id=customer.id, token_hash=token_digest(activation_token), expires_at=activation_expires, purpose="activation"))
    activation_url = f"{settings.email_public_base_url.rstrip('/')}/activate?token={activation_token}"
    _queue_user_email(db, customer, f"customer-activation:{customer.id}", "Activate your Atbridge customer account", f"Your Atbridge customer account has been created. Choose your password using this secure activation link: {activation_url}. The link expires in 30 minutes.", html_message=f"<p>Your Atbridge customer account has been created.</p><p><a href=\"{escape(activation_url)}\">Activate your account</a></p><p>This secure link expires in 30 minutes.</p>")
    audit(db, actor.id, "staff.customer_created", "user", str(customer.id), "customer_authorization=true; registration_source=ADMIN_ASSISTED; activation_link=issued")
    db.commit()
    db.refresh(customer)
    return customer


@app.get("/api/v1/admin/customers/{customer_id}/onboarding", response_model=OnboardingStateOut)
def admin_customer_onboarding(customer_id: int, _: User = Depends(require_roles("super_admin", "administrator", "compliance_officer", "loan_officer", "credit_officer", "management")), db: Session = Depends(get_db)):
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    return onboarding_state(db, customer)


@app.patch("/api/v1/admin/customers/{customer_id}/onboarding/draft", response_model=OnboardingStateOut)
def save_admin_customer_onboarding_draft(customer_id: int, payload: DraftSaveIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    if actor.role != "super_admin" and not (has_permission(db, actor, "customers.onboarding.manage") or has_permission(db, actor, "customers.edit")):
        raise HTTPException(status_code=403, detail="Insufficient permission to manage customer onboarding")
    customer = db.get(User, customer_id)
    if not customer or customer.role != "customer":
        raise HTTPException(status_code=404, detail="Customer not found")
    _ensure_kyc_scope(actor, customer, db)
    progress = ensure_onboarding_progress(db, customer.id)
    draft = json.loads(progress.draft_json or "{}")
    draft[str(payload.step)] = payload.data
    progress.draft_json = json.dumps(draft)
    progress.current_step = max(progress.current_step, payload.step)
    customer.profile.updated_by_admin_id = actor.id
    audit(db, actor.id, "customer.onboarding.draft_saved", "user", str(customer.id), f"step={payload.step}")
    db.commit()
    db.refresh(customer)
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
    loan_products_module = db.scalar(select(Module).where(Module.module_key == "loan-products"))
    if not loan_products_module or not operational_for_portal(db, loan_products_module, "customer"):
        return None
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
    ensure_module_enabled(db, user, "loan-products", "admin")
    ensure_permission(db, user, "loan_products.view", "applications.view", "loan_approvals.view", any_permission=True)
    return [managed_product_payload(db, product) for product in db.scalars(select(LoanProduct).order_by(LoanProduct.name))]


@app.post("/api/v1/admin/loan-products", response_model=LoanProductManageOut, status_code=201)
def create_product(payload: LoanProductManageIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    ensure_module_enabled(db, user, "loan-products", "admin")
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
    ensure_module_enabled(db, user, "loan-products", "admin")
    ensure_permission(db, user, "loan_products.view", "applications.view", "loan_approvals.view", any_permission=True)
    product = db.get(LoanProduct, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Loan product not found")
    return managed_product_payload(db, product)


@app.patch("/api/v1/admin/loan-products/{product_id}", response_model=LoanProductManageOut)
def update_product(product_id: int, payload: LoanProductManageIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin", "administrator")(user)
    ensure_module_enabled(db, user, "loan-products", "admin")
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
    ensure_module_enabled(db, actor, "loan-products", "admin")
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
    ensure_module_enabled(db, user, "loan-products", "admin")
    ensure_permission(db, user, "loan_products.view", "applications.view", "loan_approvals.view", any_permission=True)
    if not db.get(LoanProduct, product_id):
        raise HTTPException(status_code=404, detail="Loan product not found")
    return list(db.scalars(select(LoanProductVersion).where(LoanProductVersion.product_id == product_id).order_by(LoanProductVersion.version.desc())))


@app.get("/api/v1/admin/loan-products/{product_id}/applications", response_model=list[AdminLoanApplicationOut])
def product_applications(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-products", "admin")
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
        "document_type": template.document_type,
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
    templates = db.scalars(select(OfferLetterTemplate).where(OfferLetterTemplate.status == "published", OfferLetterTemplate.document_type == "offer_letter").order_by(OfferLetterTemplate.name)).all()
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
    ensure_module_enabled(db, user, "offer-letters", "admin")
    ensure_permission(db, user, "loan_offers.manage_templates" if write else "loan_offers.view", "loan_offers.manage_templates", any_permission=True)


@app.get("/api/v1/admin/offers")
def admin_generated_offers(status_filter: str | None = None, search: str | None = None, skip: int = 0, limit: int = 25, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "offer-letters", "admin")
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
    ensure_module_enabled(db, user, "offer-letters", "admin")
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
    ensure_module_enabled(db, user, "offer-letters", "admin")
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
    ensure_module_enabled(db, user, "offer-letters", "admin")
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
    template = OfferLetterTemplate(name=payload.name.strip(), description=payload.description.strip(), document_type=payload.document_type, status="draft", created_by_id=user.id, updated_by_id=user.id)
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
    template.document_type = payload.document_type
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
    copy = OfferLetterTemplate(name=f"{source.name} (Copy)", description=source.description, document_type=source.document_type, status="draft", created_by_id=user.id, updated_by_id=user.id)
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
    ensure_module_enabled(db, user, "loan-applications", "customer")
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
        _queue_user_email(db, db.get(User, user_id), f"notification:{event_key}", title, message)


APPROVAL_PENDING_STATUSES = ("pending_approval", "awaiting_approval")
APPROVAL_QUEUE_STATUSES = (*APPROVAL_PENDING_STATUSES, "under_review", "approved", "rejected")
APPLICATION_PENDING_STATUSES = ("submitted", "resubmitted", *APPROVAL_PENDING_STATUSES)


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


def collection_profile(db: Session, user_id: int) -> CollectionAgentProfile | None:
    return db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.user_id == user_id, CollectionAgentProfile.is_active.is_(True)))


def collection_scope_ids(db: Session, user: User) -> list[int] | None:
    """Return the permitted agent IDs, or None for an authorised manager."""
    if user.role in {"super_admin", "administrator", "management"} or has_permission(db, user, "collections.agents.view"):
        return None
    profile = collection_profile(db, user.id)
    if profile or user.role == "collection_agent":
        return [user.id]
    raise HTTPException(status_code=403, detail="Collection responsibility is not assigned to this account")


def ensure_collection_assignment(db: Session, user: User, loan_id: int) -> int:
    """Return the agent identity used for a collection and enforce assignment scope."""
    profile = collection_profile(db, user.id)
    if user.role == "collection_agent" or profile:
        assignment = db.scalar(select(CollectionAssignment).where(CollectionAssignment.agent_id == user.id, CollectionAssignment.loan_id == loan_id, CollectionAssignment.status == "active"))
        if not assignment:
            raise HTTPException(status_code=403, detail="This loan is not assigned to your collection workload")
        return user.id
    return user.id


def collection_agent_payload(db: Session, agent: User) -> dict:
    profile = db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.user_id == agent.id))
    assigned = int(db.scalar(select(func.count(CollectionAssignment.id)).where(CollectionAssignment.agent_id == agent.id, CollectionAssignment.status == "active")) or 0)
    confirmed = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.collection_agent_id == agent.id, Repayment.payment_method == "agent_collection", Repayment.status.in_(("confirmed", "posted")))) or Decimal("0")
    remitted = db.scalar(select(func.coalesce(func.sum(AgentRemittance.amount_remitted), 0)).where(AgentRemittance.agent_id == agent.id, AgentRemittance.status.in_(("verified", "reconciled")))) or Decimal("0")
    branches = json.loads(profile.authorized_branches_json or "[]") if profile else []
    return {"id": agent.id, "name": f"{agent.first_name} {agent.last_name}".strip(), "email": agent.email, "phone": agent.phone, "active": agent.is_active and (profile.is_active if profile else True), "agent_reference": profile.agent_reference if profile else None, "branch": profile.branch if profile else None, "authorized_branches": branches, "supervisor_id": profile.supervisor_id if profile else None, "assigned_loans": assigned, "confirmed_collections": str(money(confirmed)), "verified_remittances": str(money(remitted)), "unremitted": str(money(max(Decimal("0"), confirmed - remitted)))}


def users_with_permission(db: Session, permission: str) -> list[User]:
    return [item for item in db.scalars(select(User).where(User.is_active.is_(True), User.role != "customer")) if has_permission(db, item, permission)]


def draft_response(draft: LoanApplicationDraft) -> LoanApplicationDraftOut:
    return LoanApplicationDraftOut(id=draft.id, customer_id=draft.customer_id, product_id=draft.product_id, data=json.loads(draft.data_json or "{}"), status=draft.status, created_at=draft.created_at, updated_at=draft.updated_at)


@app.get("/api/v1/customer/loan-applications/drafts", response_model=list[LoanApplicationDraftOut])
def customer_application_drafts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    ensure_module_enabled(db, user, "loan-applications", "customer")
    return [draft_response(draft) for draft in db.scalars(select(LoanApplicationDraft).where(LoanApplicationDraft.customer_id == user.id, LoanApplicationDraft.status == "draft").order_by(LoanApplicationDraft.updated_at.desc()))]


@app.post("/api/v1/customer/loan-applications/drafts", response_model=LoanApplicationDraftOut, status_code=201)
def create_application_draft(payload: LoanApplicationDraftIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if user.role != "customer":
        raise HTTPException(status_code=403, detail="Customer account required")
    ensure_module_enabled(db, user, "loan-applications", "customer")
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
    ensure_module_enabled(db, user, "loan-applications", "customer")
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
    ensure_module_enabled(db, user, "loan-applications", "customer")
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
    ensure_module_enabled(db, user, "loan-applications", "customer" if user.role == "customer" else "admin")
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
    ensure_module_enabled(db, user, "loan-applications", "customer")
    return list(db.scalars(select(LoanApplication).where(LoanApplication.applicant_id == user.id).order_by(LoanApplication.created_at.desc())))


@app.get("/api/v1/admin/loan-applications", response_model=list[AdminLoanApplicationOut])
def admin_applications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-applications", "admin")
    ensure_permission(db, user, "applications.view")
    applications = list(db.scalars(select(LoanApplication).order_by(LoanApplication.created_at.desc())))
    return admin_application_payloads(db, applications)


@app.get("/api/v1/admin/loan-approvals", response_model=list[AdminLoanApplicationOut])
def admin_loan_approvals(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-approvals", "admin")
    ensure_permission(db, user, "loan_approvals.view")
    applications = list(db.scalars(select(LoanApplication).where(LoanApplication.status.in_(APPROVAL_QUEUE_STATUSES)).order_by(LoanApplication.updated_at.desc())))
    return admin_application_payloads(db, applications)


@app.get("/api/v1/admin/loan-approvals/count")
def admin_loan_approval_count(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-approvals", "admin")
    ensure_permission(db, user, "loan_approvals.view")
    return {"count": db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status.in_(APPROVAL_PENDING_STATUSES))) or 0}


@app.get("/api/v1/admin/loan-applications/count")
def admin_loan_application_count(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-applications", "admin")
    ensure_permission(db, user, "applications.view")
    return {"count": db.scalar(select(func.count(LoanApplication.id)).where(LoanApplication.status.in_(APPLICATION_PENDING_STATUSES))) or 0}


@app.get("/api/v1/admin/loan-applications/{application_id}", response_model=AdminLoanApplicationOut)
def admin_application_detail(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-applications", "admin")
    ensure_permission(db, user, "applications.view", "loan_approvals.view", any_permission=True)
    application = db.get(LoanApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    return admin_application_payloads(db, [application])[0]


@app.get("/api/v1/customer/loan-applications/{application_id}", response_model=LoanApplicationOut)
def customer_application_detail(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-applications", "customer")
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    return application


@app.get("/api/v1/customer/loan-applications/{application_id}/history", response_model=list[LoanApplicationStatusHistoryOut])
def customer_application_history(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-applications", "customer")
    application = db.get(LoanApplication, application_id)
    if not application or application.applicant_id != user.id or user.role != "customer":
        raise HTTPException(status_code=404, detail="Application not found")
    return list(db.scalars(select(LoanApplicationStatusHistory).where(LoanApplicationStatusHistory.application_id == application_id).order_by(LoanApplicationStatusHistory.created_at)))


@app.post("/api/v1/customer/loan-applications/{application_id}/withdraw", response_model=LoanApplicationOut)
def withdraw_customer_application(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "loan-applications", "customer")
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
    ensure_module_enabled(db, user, "loan-applications", "admin")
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
    ensure_module_enabled(db, user, "loan-applications", "customer")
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
    ensure_module_enabled(db, user, "loan-applications", "admin")
    ensure_permission(db, user, "applications.view", "loan_approvals.view", any_permission=True)
    if not db.get(LoanApplication, application_id):
        raise HTTPException(status_code=404, detail="Application not found")
    events = list(db.scalars(select(LoanApplicationStatusHistory).where(LoanApplicationStatusHistory.application_id == application_id).order_by(LoanApplicationStatusHistory.created_at)))
    return admin_application_history_payloads(db, events)


@app.post("/api/v1/admin/loan-applications/{application_id}/submit-for-approval", response_model=LoanApplicationOut)
def submit_for_approval(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "loan-applications", "admin")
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
    ensure_module_enabled(db, user, "interest-adjustments", "admin")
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
    ensure_module_enabled(db, user, "loan-approvals", "admin")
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
    ensure_module_enabled(db, user, "offer-letters", "admin")
    ensure_permission(db, user, "loan_approvals.view", "loan_approvals.approve", "applications.view", any_permission=True)
    application = db.get(LoanApplication, application_id)
    if not application:
        raise HTTPException(status_code=404, detail="Application not found")
    return [{"id": template.id, "name": template.name, "version": version.version, "is_default": is_default} for template, version, is_default in eligible_offer_templates(db, application.product_id)]


@app.post("/api/v1/admin/loan-applications/{application_id}/reject", response_model=LoanApplicationOut)
def reject_application(application_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "loan-applications", "admin")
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
    ensure_module_enabled(db, user, "offer-letters", "customer" if user.role == "customer" else "admin")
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
    ensure_module_enabled(db, user, "offer-letters", "customer")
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
    ensure_module_enabled(db, user, "offer-letters", "customer")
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
    ensure_module_enabled(db, user, "offer-letters", "customer")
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
    ensure_module_enabled(db, user, "offer-letters", "customer")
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
    ensure_module_enabled(db, user, "offer-letters", "customer")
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
    ensure_module_enabled(db, user, "offer-letters", "customer")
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
    ensure_module_enabled(db, user, "offer-letters", "customer")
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
    ensure_module_enabled(db, auth, "offer-letters", "admin")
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
    ensure_module_enabled(db, auth, "offer-letters", "admin")
    ensure_permission(db, auth, "loan_offers.view")
    application = db.get(LoanApplication, application_id)
    offer = current_offer(db, application_id, ("accepted",)) if application else None
    if not application or not offer:
        raise HTTPException(status_code=404, detail="Accepted offer not found")
    document, path = accepted_offer_document_file(db, offer)
    return FileResponse(path, media_type=document.mime_type, filename=f"Atbridge-Loan-Offer-{offer.id}-accepted.pdf", content_disposition_type="inline")


@app.get("/api/v1/admin/loan-applications/{application_id}/offer/acceptance")
def admin_offer_acceptance(application_id: int, auth=Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, auth, "offer-letters", "admin")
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
    ensure_module_enabled(db, user, "loan-disbursements", "admin")
    # Serialize disbursement attempts for the application. This prevents two
    # concurrent requests from both passing the pre-disbursement checks before
    # the unique loan/application constraint is reached.
    application = db.scalar(select(LoanApplication).where(LoanApplication.id == application_id).with_for_update())
    if not application or application.status != "offer_accepted":
        raise HTTPException(status_code=409, detail="Disbursement requires an accepted offer")
    existing_disbursement = db.scalar(select(Disbursement).where(Disbursement.idempotency_key == payload.idempotency_key).with_for_update())
    if existing_disbursement:
        return db.get(Loan, existing_disbursement.loan_id)
    existing_loan = db.scalar(select(Loan).where(Loan.application_id == application_id).with_for_update())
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
    product = db.get(LoanProduct, application.product_id)
    repayment_frequency = product.repayment_frequency if product else "monthly"
    loan = Loan(reference=f"ATL-{secrets.token_hex(5).upper()}", application_id=application.id, customer_id=application.applicant_id, product_id=application.product_id, principal=offer.principal, interest_amount=offer.interest_amount, total_repayable=offer.total_repayable, principal_outstanding=offer.principal, interest_outstanding=offer.interest_amount, term_months=application.term_months, term_days=application.term_days, repayment_frequency=repayment_frequency, status="active")
    db.add(loan)
    db.flush()
    terms = {"principal": offer.principal, "interest_amount": offer.interest_amount, "installment_amount": offer.installment_amount, "term_months": application.term_months, "term_days": application.term_days or 0, "repayment_frequency": repayment_frequency}
    db.add_all(build_schedule(loan.id, date.today(), terms))
    accounts = ledger_accounts(db)
    _post_financial_entry(db, source_type="disbursement", source_id=str(loan.id), description=f"Loan disbursement {loan.reference}", actor_id=user.id, lines=[(accounts["loan_receivable"], loan.principal, Decimal("0"), loan.id), (accounts["cash"], Decimal("0"), loan.principal, loan.id)])
    disbursement = Disbursement(loan_id=loan.id, reference=f"DSB-{secrets.token_hex(6).upper()}", idempotency_key=payload.idempotency_key, amount=loan.principal, recorded_by_id=user.id)
    db.add(disbursement)
    db.flush()
    property_purchase = db.scalar(select(PropertyPurchase).where(PropertyPurchase.loan_application_id == application.id, PropertyPurchase.status.in_(("reserved", "payment_in_progress", "fully_paid"))))
    if property_purchase and not db.scalar(select(PropertyFundingAllocation.id).where(PropertyFundingAllocation.disbursement_id == disbursement.id)):
        verified_customer_funding = db.scalar(select(func.coalesce(func.sum(PropertyPayment.amount), 0)).where(PropertyPayment.purchase_id == property_purchase.id, PropertyPayment.status == "verified")) or Decimal("0")
        verified_loan_funding = db.scalar(select(func.coalesce(func.sum(PropertyFundingAllocation.amount), 0)).where(PropertyFundingAllocation.purchase_id == property_purchase.id, PropertyFundingAllocation.status == "verified")) or Decimal("0")
        allocation_amount = min(loan.principal, max(Decimal("0"), property_purchase.agreed_price - verified_customer_funding - verified_loan_funding))
        if allocation_amount > 0:
            db.add(PropertyFundingAllocation(purchase_id=property_purchase.id, loan_id=loan.id, disbursement_id=disbursement.id, amount=allocation_amount, allocated_by_id=user.id))
    application.status = "disbursed"
    audit(db, user.id, "loan.disbursed", "loan", str(loan.id))
    db.commit()
    db.refresh(loan)
    return loan


@app.get("/api/v1/loans", response_model=list[LoanOut])
def list_loans(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "active-loans", "customer" if user.role == "customer" else "admin")
    query = select(Loan)
    if user.role == "customer":
        query = query.where(Loan.customer_id == user.id)
    elif user.role not in {"super_admin", "administrator", "accountant", "loan_officer", "credit_officer", "approving_officer", "management", "recovery_officer"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    return list(db.scalars(query.order_by(Loan.disbursed_at.desc())))


@app.get("/api/v1/loans/{loan_id}", response_model=LoanOut)
def loan_detail(loan_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "active-loans", "customer" if user.role == "customer" else "admin")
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
    ensure_module_enabled(db, user, "active-loans", "customer" if user.role == "customer" else "admin")
    loan = db.get(Loan, loan_id)
    if not loan or (user.role == "customer" and loan.customer_id != user.id):
        raise HTTPException(status_code=404, detail="Loan not found")
    if user.role != "customer" and user.role not in {"super_admin", "administrator", "accountant", "loan_officer", "credit_officer", "approving_officer", "management", "collection_agent", "recovery_officer"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    disbursement = db.scalar(select(Disbursement).where(Disbursement.loan_id == loan.id))
    entries: list[StatementEntryOut] = []
    if disbursement:
        entries.append(StatementEntryOut(date=disbursement.confirmed_at.date().isoformat(), reference=disbursement.reference, entry_type="disbursement", amount=disbursement.amount))
    repayments = list(db.scalars(select(Repayment).where(Repayment.loan_id == loan.id, Repayment.status.in_(("confirmed", "posted"))).order_by(Repayment.received_at)))
    entries.extend(StatementEntryOut(date=repayment.received_at.date().isoformat(), reference=repayment.reference, entry_type="repayment", amount=repayment.amount, principal_allocated=repayment.principal_allocated, interest_allocated=repayment.interest_allocated) for repayment in repayments)
    return LoanStatementOut(loan_id=loan.id, reference=loan.reference, principal=loan.principal, total_repayable=loan.total_repayable, principal_outstanding=loan.principal_outstanding, interest_outstanding=loan.interest_outstanding, entries=entries)


def _refresh_installment_status(installment: LoanInstallment, as_of: date | None = None) -> None:
    as_of = as_of or date.today()
    principal_remaining = money(installment.principal_due - installment.principal_paid)
    interest_remaining = money(installment.interest_due - installment.interest_paid)
    fee_remaining = money((installment.fee_due or Decimal("0")) - (installment.fee_paid or Decimal("0")) )
    penalty_remaining = money((installment.penalty_due or Decimal("0")) - (installment.penalty_paid or Decimal("0")) )
    if principal_remaining <= 0 and interest_remaining <= 0 and fee_remaining <= 0 and penalty_remaining <= 0:
        installment.status = "paid"
        installment.paid_at = installment.paid_at or datetime.now(timezone.utc)
    elif installment.principal_paid or installment.interest_paid or installment.fee_paid or installment.penalty_paid:
        installment.status = "overdue" if date.fromisoformat(installment.due_date) < as_of else "partially_paid"
    elif date.fromisoformat(installment.due_date) < as_of:
        installment.status = "overdue"
    elif date.fromisoformat(installment.due_date) == as_of:
        installment.status = "due_today"
    else:
        installment.status = "upcoming"


def _settlement_components(db: Session, loan: Loan) -> dict:
    repayments = list(db.scalars(select(Repayment).where(Repayment.loan_id == loan.id, Repayment.status.in_(("confirmed", "posted"))).order_by(Repayment.received_at)))
    fee_outstanding = Decimal("0")
    penalty_outstanding = Decimal("0")
    installment_checks = []
    for installment in loan.installments:
        fee_remaining = money((installment.fee_due or 0) - (installment.fee_paid or 0))
        penalty_remaining = money((installment.penalty_due or 0) - (installment.penalty_paid or 0))
        fee_outstanding += max(Decimal("0"), fee_remaining)
        penalty_outstanding += max(Decimal("0"), penalty_remaining)
        installment_checks.append({"installment": installment.installment_number, "status": installment.status, "remaining": str(money(max(Decimal("0"), installment.principal_due + installment.interest_due + (installment.fee_due or 0) + (installment.penalty_due or 0) - installment.principal_paid - installment.interest_paid - (installment.fee_paid or 0) - (installment.penalty_paid or 0))) )})
    pending_count = int(db.scalar(select(func.count(Repayment.id)).where(Repayment.loan_id == loan.id, Repayment.status == "pending_verification")) or 0)
    principal_repaid = money(sum((item.principal_allocated for item in repayments), Decimal("0")))
    interest_repaid = money(sum((item.interest_allocated for item in repayments), Decimal("0")))
    fees_repaid = money(sum((item.fee_allocated for item in repayments), Decimal("0")))
    penalties_repaid = money(sum((item.penalty_allocated for item in repayments), Decimal("0")))
    total_repaid = money(sum((item.amount for item in repayments), Decimal("0")))
    excess_payment = money(db.scalar(select(func.coalesce(func.sum(UnappliedCredit.amount - UnappliedCredit.amount_applied), 0)).where(UnappliedCredit.loan_id == loan.id, UnappliedCredit.status == "available")) or Decimal("0"))
    balance = money(max(Decimal("0"), loan.principal_outstanding + loan.interest_outstanding + fee_outstanding + penalty_outstanding))
    checks = [
        {"code": "disbursed", "label": "Loan was successfully disbursed", "status": "passed" if loan.disbursed_at else "failed"},
        {"code": "principal", "label": "Applicable principal has been satisfied", "status": "passed" if loan.principal_outstanding == 0 else "pending"},
        {"code": "interest", "label": "Applicable interest has been satisfied", "status": "passed" if loan.interest_outstanding == 0 else "pending"},
        {"code": "fees_penalties", "label": "Applicable fees and penalties have been satisfied", "status": "passed" if fee_outstanding == 0 and penalty_outstanding == 0 else "pending"},
        {"code": "allocations", "label": "Repayment allocations are complete", "status": "passed" if pending_count == 0 else "pending"},
        {"code": "reconciliation", "label": "No unresolved payment verification prevents closure", "status": "passed" if pending_count == 0 else "pending"},
    ]
    return {"repayments": repayments, "principal_repaid": principal_repaid, "interest_repaid": interest_repaid, "fees_repaid": fees_repaid, "penalties_repaid": penalties_repaid, "total_repaid": total_repaid, "excess_payment": excess_payment, "balance": balance, "pending_count": pending_count, "checks": checks, "installments": installment_checks}


def _assess_and_finalize_settlement(db: Session, loan: Loan, actor_id: int | None = None) -> LoanSettlement | None:
    """Create one immutable closure snapshot only after authoritative balances are zero."""
    components = _settlement_components(db, loan)
    if components["balance"] != 0 or components["pending_count"]:
        return None
    existing = db.scalar(select(LoanSettlement).where(LoanSettlement.loan_id == loan.id, LoanSettlement.status.in_(("settled", "completed", "pending_closure"))).order_by(LoanSettlement.created_at.desc()))
    if existing and existing.status in {"settled", "completed"}:
        loan.status = "settled"
        return existing
    has_recovery = bool(db.scalar(select(RecoveryCase.id).where(RecoveryCase.loan_id == loan.id)))
    settlement_type = "recovery" if has_recovery else "normal"
    settlement_date = max((item.payment_date for item in components["repayments"]), default=date.today().isoformat())
    settlement = existing or LoanSettlement(reference=f"STL-{secrets.token_hex(6).upper()}", loan_id=loan.id, customer_id=loan.customer_id)
    settlement.settlement_type = settlement_type
    settlement.status = "settled"
    settlement.settlement_date = settlement_date
    settlement.original_principal = money(loan.principal)
    settlement.principal_repaid = components["principal_repaid"]
    settlement.interest_repaid = components["interest_repaid"]
    settlement.fees_repaid = components["fees_repaid"]
    settlement.penalties_repaid = components["penalties_repaid"]
    settlement.total_repaid = components["total_repaid"]
    settlement.excess_payment = components["excess_payment"]
    settlement.outstanding_balance = components["balance"]
    settlement.statement_status = "available"
    settlement.validation_json = json.dumps(components["checks"])
    settlement.calculation_json = json.dumps({"settlement_basis": "authoritative loan and verified repayment balances", "installments": components["installments"]})
    settlement.finalized_by_id = actor_id
    db.add(settlement)
    db.flush()
    _try_generate_clearance_document(db, settlement, loan, actor_id)
    loan.status = "settled"
    active_cases = list(db.scalars(select(RecoveryCase).where(RecoveryCase.loan_id == loan.id, RecoveryCase.status.not_in(("resolved", "closed")))))
    for case in active_cases:
        case.status = "resolved"
        case.resolved_at = datetime.now(timezone.utc)
        case.resolution_reason = "Loan fully settled through verified repayments"
    audit(db, actor_id, "loan.settlement.completed", "loan_settlement", settlement.reference, f"{settlement_type} settlement completed")
    return settlement


def _confirm_repayment(db: Session, repayment: Repayment, user: User) -> None:
    if repayment.status in {"confirmed", "posted"} and repayment.verified_at:
        return
    loan = db.get(Loan, repayment.loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    amount = money(repayment.amount)
    remaining = amount
    interest_allocated = Decimal("0")
    principal_allocated = Decimal("0")
    fee_allocated = Decimal("0")
    penalty_allocated = Decimal("0")
    installments = list(db.scalars(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id).order_by(LoanInstallment.installment_number)))
    for installment in installments:
        if remaining <= 0:
            break
        # Preserve the existing Atbridge allocation order: interest first,
        # then principal. Fees and penalties are only allocated when recorded
        # on an installment by an authorised policy workflow.
        interest_part = min(remaining, money(installment.interest_due - installment.interest_paid))
        installment.interest_paid = money(installment.interest_paid + interest_part)
        remaining = money(remaining - interest_part)
        principal_part = min(remaining, money(installment.principal_due - installment.principal_paid))
        installment.principal_paid = money(installment.principal_paid + principal_part)
        remaining = money(remaining - principal_part)
        fee_part = min(remaining, money((installment.fee_due or 0) - (installment.fee_paid or 0)))
        installment.fee_paid = money((installment.fee_paid or 0) + fee_part)
        remaining = money(remaining - fee_part)
        penalty_part = min(remaining, money((installment.penalty_due or 0) - (installment.penalty_paid or 0)))
        installment.penalty_paid = money((installment.penalty_paid or 0) + penalty_part)
        remaining = money(remaining - penalty_part)
        interest_allocated += interest_part
        principal_allocated += principal_part
        fee_allocated += fee_part
        penalty_allocated += penalty_part
        if any((interest_part, principal_part, fee_part, penalty_part)):
            db.add(RepaymentAllocation(repayment_id=repayment.id, installment_id=installment.id, principal_amount=principal_part, interest_amount=interest_part, fee_amount=fee_part, penalty_amount=penalty_part))
        _refresh_installment_status(installment)
    unallocated = money(remaining)
    repayment.interest_allocated = money(interest_allocated)
    repayment.principal_allocated = money(principal_allocated)
    repayment.fee_allocated = money(fee_allocated)
    repayment.penalty_allocated = money(penalty_allocated)
    repayment.unallocated_amount = unallocated
    loan.interest_outstanding = money(max(Decimal("0"), loan.interest_outstanding - interest_allocated))
    loan.principal_outstanding = money(max(Decimal("0"), loan.principal_outstanding - principal_allocated))
    if unallocated > 0:
        db.add(UnappliedCredit(customer_id=loan.customer_id, loan_id=loan.id, repayment_id=repayment.id, amount=unallocated))
    repayment.status = "confirmed"
    repayment.verification_status = "confirmed"
    repayment.verified_by_id = user.id
    repayment.verified_at = repayment.verified_at or datetime.now(timezone.utc)
    repayment.receipt_reference = repayment.receipt_reference or f"RCT-{secrets.token_hex(6).upper()}"
    accounts = ledger_accounts(db)
    lines = [(accounts["cash"], amount, Decimal("0"), loan.id)]
    if principal_allocated:
        lines.append((accounts["loan_receivable"], Decimal("0"), principal_allocated, loan.id))
    if interest_allocated:
        lines.append((accounts["interest_income"], Decimal("0"), interest_allocated, loan.id))
    if fee_allocated:
        lines.append((accounts["fee_income"], Decimal("0"), fee_allocated, loan.id))
    if penalty_allocated:
        lines.append((accounts["penalty_income"], Decimal("0"), penalty_allocated, loan.id))
    if unallocated:
        lines.append((accounts["unapplied_credit"], Decimal("0"), unallocated, loan.id))
    _post_financial_entry(db, source_type="repayment", source_id=str(repayment.id), description=f"Repayment {repayment.reference}", actor_id=user.id, lines=lines)
    audit(db, user.id, "loan.repayment.posted", "repayment", str(repayment.id), f"{repayment.payment_method} payment posted")
    _assess_and_finalize_settlement(db, loan, user.id)


def _repayment_out(repayment: Repayment) -> RepaymentOut:
    return RepaymentOut.model_validate(repayment)


def _recovery_overdue(loan: Loan, as_of: date) -> dict | None:
    overdue_amount = Decimal("0")
    earliest_due: date | None = None
    overdue_installments = []
    for installment in loan.installments:
        due_date = date.fromisoformat(installment.due_date)
        if due_date >= as_of:
            continue
        required = money(installment.principal_due + installment.interest_due + (installment.fee_due or 0) + (installment.penalty_due or 0))
        paid = money(installment.principal_paid + installment.interest_paid + (installment.fee_paid or 0) + (installment.penalty_paid or 0))
        remaining = money(max(Decimal("0"), required - paid))
        if remaining <= 0:
            continue
        overdue_amount += remaining
        earliest_due = min(earliest_due, due_date) if earliest_due else due_date
        overdue_installments.append({"number": installment.installment_number, "due_date": due_date.isoformat(), "amount": remaining, "status": installment.status})
    if overdue_amount <= 0 or earliest_due is None:
        return None
    return {"amount": money(overdue_amount), "days_overdue": (as_of - earliest_due).days, "earliest_due_date": earliest_due.isoformat(), "installments": overdue_installments}


def _recovery_branch_allowed(db: Session, user: User, customer: User) -> bool:
    if user.role in {"super_admin", "administrator", "management"}:
        return True
    branch = _kyc_staff_branch(db, user)
    return not branch or bool(customer.profile and customer.profile.branch == branch)


def _sync_recovery_cases(db: Session, actor: User, as_of: date) -> list[dict]:
    rows: list[dict] = []
    loans = list(db.scalars(select(Loan).where(Loan.status.in_(("active", "overdue"))).order_by(Loan.id)))
    for loan in loans:
        customer = db.get(User, loan.customer_id)
        if not customer:
            continue
        if not _recovery_branch_allowed(db, actor, customer):
            continue
        overdue = _recovery_overdue(loan, as_of)
        branch = customer.profile.branch if customer.profile else None
        active_case = db.scalar(select(RecoveryCase).where(RecoveryCase.loan_id == loan.id, RecoveryCase.status.not_in(("resolved", "closed"))).order_by(RecoveryCase.opened_at.desc()))
        if overdue and not active_case:
            active_case = RecoveryCase(reference=f"REC-{secrets.token_hex(5).upper()}", loan_id=loan.id, customer_id=loan.customer_id, branch=branch, status="open")
            db.add(active_case)
            db.flush()
            db.add(RecoveryActivity(case_id=active_case.id, actor_id=actor.id, activity_type="case_opened", remarks="Case opened automatically from overdue schedule."))
        elif not overdue and active_case:
            active_case.status = "resolved"
            active_case.resolved_at = datetime.now(timezone.utc)
            active_case.resolution_reason = "Overdue schedule balance cleared"
        if overdue:
            rows.append({"loan": loan, "customer": customer, "profile": customer.profile, "overdue": overdue, "case": active_case})
    return rows


def _recovery_case_payload(db: Session, row: dict) -> dict:
    loan: Loan = row["loan"]
    customer: User = row["customer"]
    profile: CustomerProfile | None = row["profile"]
    product = db.get(LoanProduct, loan.product_id)
    case: RecoveryCase | None = row.get("case")
    assigned = db.get(User, case.assigned_officer_id) if case and case.assigned_officer_id else None
    return {
        "id": case.id if case else None,
        "reference": case.reference if case else None,
        "loan_id": loan.id,
        "loan_reference": loan.reference,
        "customer_id": customer.id,
        "customer_name": f"{customer.first_name} {customer.last_name}".strip(),
        "customer_reference": profile.customer_reference if profile else None,
        "phone": customer.phone,
        "product_name": product.name if product else "Loan",
        "branch": profile.branch if profile else None,
        "overdue_amount": str(row["overdue"]["amount"]),
        "days_overdue": row["overdue"]["days_overdue"],
        "earliest_due_date": row["overdue"]["earliest_due_date"],
        "overdue_installments": row["overdue"]["installments"],
        "outstanding_balance": str(money(loan.principal_outstanding + loan.interest_outstanding)),
        "status": case.status if case else "open",
        "assigned_officer": {"id": assigned.id, "name": f"{assigned.first_name} {assigned.last_name}".strip()} if assigned else None,
        "opened_at": case.opened_at.isoformat() if case else None,
    }


def _recovery_summary(db: Session, rows: list[dict], as_of: date) -> dict:
    overdue_amount = money(sum((item["overdue"]["amount"] for item in rows), Decimal("0")))
    aging = {"1-7": 0, "8-30": 0, "31-60": 0, "61-90": 0, "90+": 0}
    for item in rows:
        days = item["overdue"]["days_overdue"]
        bucket = "1-7" if days <= 7 else "8-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "90+"
        aging[bucket] += 1
    month_start = as_of.replace(day=1)
    recovered = Decimal("0")
    overdue_loan_ids = {item["loan"].id for item in rows}
    for repayment in db.scalars(select(Repayment).where(Repayment.status.in_(("confirmed", "posted")))):
        try:
            payment_date = date.fromisoformat(repayment.payment_date)
        except (TypeError, ValueError):
            continue
        if month_start <= payment_date <= as_of and repayment.loan_id in overdue_loan_ids:
            recovered += repayment.amount
    promise_count = db.scalar(select(func.count(RecoveryPromise.id)).where(RecoveryPromise.status == "pending", RecoveryPromise.promised_date >= as_of.isoformat())) or 0
    denominator = recovered + overdue_amount
    return {"overdue_loans": len(rows), "overdue_amount": str(money(overdue_amount)), "active_cases": sum(1 for item in rows if item.get("case") and item["case"].status not in {"resolved", "closed"}), "promises_to_pay": int(promise_count), "recovered_this_month": str(money(recovered)), "recovery_rate": str(round((recovered / denominator * 100) if denominator else Decimal("0"), 2)), "aging": aging, "as_of": as_of.isoformat(), "recovery_rate_definition": "Confirmed repayments this month on loans currently in the overdue queue divided by those repayments plus current overdue amount."}


@app.get("/api/v1/admin/loan-recovery")
def loan_recovery_queue(q: str = "", status_filter: str = "", branch: str = "", aging: str = "", skip: int = 0, limit: int = 50, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-recovery", "admin")
    ensure_permission(db, user, "loan_recovery.view")
    as_of = date.today()
    all_rows = [item for item in _sync_recovery_cases(db, user, as_of) if _recovery_branch_allowed(db, user, item["customer"])]
    rows = list(all_rows)
    query = q.strip().lower()
    if query:
        rows = [item for item in rows if query in " ".join((item["loan"].reference, item["customer"].first_name, item["customer"].last_name, item["customer"].email, item["profile"].customer_reference if item["profile"] and item["profile"].customer_reference else "")).lower()]
    if branch:
        rows = [item for item in rows if (item["profile"].branch if item["profile"] else "") == branch]
    if status_filter:
        rows = [item for item in rows if item["case"] and item["case"].status == status_filter]
    if aging:
        ranges = {"1-7": (1, 7), "8-30": (8, 30), "31-60": (31, 60), "61-90": (61, 90), "90+": (91, 10_000)}
        low, high = ranges.get(aging, (0, 10_000))
        rows = [item for item in rows if low <= item["overdue"]["days_overdue"] <= high]
    rows.sort(key=lambda item: (-item["overdue"]["days_overdue"], -item["overdue"]["amount"]))
    summary = _recovery_summary(db, all_rows, as_of)
    db.commit()
    return {"items": [_recovery_case_payload(db, item) for item in rows[max(0, skip):max(0, skip) + min(limit, 100)]], "total": len(rows), "summary": summary}


@app.get("/api/v1/admin/loan-recovery/summary")
def loan_recovery_summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Compatibility endpoint for dashboard clients that request summary separately."""
    ensure_module_enabled(db, user, "loan-recovery", "admin")
    ensure_permission(db, user, "loan_recovery.view")
    as_of = date.today()
    rows = [item for item in _sync_recovery_cases(db, user, as_of) if _recovery_branch_allowed(db, user, item["customer"])]
    summary = _recovery_summary(db, rows, as_of)
    db.commit()
    return summary


@app.get("/api/v1/admin/loan-recovery/{case_id}")
def loan_recovery_case(case_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "loan-recovery", "admin")
    ensure_permission(db, user, "loan_recovery.view")
    case = db.get(RecoveryCase, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Recovery case not found")
    customer = db.get(User, case.customer_id)
    if not customer or not _recovery_branch_allowed(db, user, customer):
        raise HTTPException(status_code=404, detail="Recovery case not found")
    loan = db.get(Loan, case.loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    overdue = _recovery_overdue(loan, date.today()) or {"amount": Decimal("0"), "days_overdue": 0, "earliest_due_date": None, "installments": []}
    row = {"loan": loan, "customer": customer, "profile": customer.profile, "overdue": overdue, "case": case}
    activities = list(db.scalars(select(RecoveryActivity).where(RecoveryActivity.case_id == case.id).order_by(RecoveryActivity.created_at.desc())))
    promises = list(db.scalars(select(RecoveryPromise).where(RecoveryPromise.case_id == case.id).order_by(RecoveryPromise.promised_date)))
    return {**_recovery_case_payload(db, row), "installments": [InstallmentOut.model_validate(item).model_dump() for item in loan.installments], "activities": [{"id": item.id, "activity_type": item.activity_type, "outcome": item.outcome, "remarks": item.remarks, "next_follow_up_date": item.next_follow_up_date, "created_at": item.created_at.isoformat()} for item in activities], "promises": [{"id": item.id, "promised_amount": str(item.promised_amount), "promised_date": item.promised_date, "status": item.status, "remarks": item.remarks, "created_at": item.created_at.isoformat()} for item in promises]}


@app.post("/api/v1/admin/loan-recovery/{case_id}/activities", status_code=201)
def add_recovery_activity(case_id: int, payload: RecoveryActivityIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "loan_recovery.manage")
    case = db.get(RecoveryCase, case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Recovery case not found")
    customer = db.get(User, case.customer_id)
    if not customer or not _recovery_branch_allowed(db, user, customer):
        raise HTTPException(status_code=404, detail="Recovery case not found")
    activity = RecoveryActivity(case_id=case.id, actor_id=user.id, activity_type=payload.activity_type, outcome=payload.outcome, remarks=payload.remarks, next_follow_up_date=payload.next_follow_up_date)
    if case.status == "open":
        case.status = "in_recovery"
    db.add(activity)
    audit(db, user.id, "loan.recovery.activity_added", "recovery_case", str(case.id), payload.activity_type)
    db.commit()
    return loan_recovery_case(case.id, user, db)


@app.post("/api/v1/admin/loan-recovery/{case_id}/promises", status_code=201)
def add_recovery_promise(case_id: int, payload: RecoveryPromiseIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_permission(db, user, "loan_recovery.manage")
    case = db.get(RecoveryCase, case_id)
    if not case or not db.get(Loan, case.loan_id):
        raise HTTPException(status_code=404, detail="Recovery case not found")
    customer = db.get(User, case.customer_id)
    if not customer or not _recovery_branch_allowed(db, user, customer):
        raise HTTPException(status_code=404, detail="Recovery case not found")
    promise = RecoveryPromise(case_id=case.id, loan_id=case.loan_id, promised_amount=money(payload.promised_amount), promised_date=payload.promised_date, remarks=payload.remarks, recorded_by_id=user.id)
    case.status = "in_recovery"
    db.add(promise)
    audit(db, user.id, "loan.recovery.promise_added", "recovery_case", str(case.id), f"Promise dated {payload.promised_date}")
    db.commit()
    return loan_recovery_case(case.id, user, db)


@app.post("/api/v1/loans/{loan_id}/repayments", response_model=RepaymentOut, status_code=201)
def record_repayment(loan_id: int, payload: RepaymentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "customer" if user.role == "customer" else "admin")
    loan = db.get(Loan, loan_id)
    if not loan or (user.role == "customer" and loan.customer_id != user.id):
        raise HTTPException(status_code=404, detail="Loan not found")
    if user.role != "customer" and user.role not in {"super_admin", "administrator", "accountant", "collection_agent"} and not has_permission(db, user, "collections.record"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    agent_id = payload.collection_agent_id
    if user.role == "collection_agent" or collection_profile(db, user.id):
        agent_id = ensure_collection_assignment(db, user, loan.id)
    duplicate = db.scalar(select(Repayment).where(Repayment.idempotency_key == payload.idempotency_key))
    if duplicate:
        return duplicate
    repayment = Repayment(loan_id=loan.id, reference=f"RCP-{secrets.token_hex(6).upper()}", idempotency_key=payload.idempotency_key, amount=money(payload.amount), payment_method=payload.payment_method, payment_date=payload.payment_date or date.today().isoformat(), transaction_reference=payload.transaction_reference, narration=payload.narration, branch=payload.branch, collection_agent_id=agent_id, recorded_by_id=user.id, status="confirmed", verification_status="confirmed")
    db.add(repayment)
    db.flush()
    _confirm_repayment(db, repayment, user)
    _queue_repayment_receipt(db, repayment)
    db.commit()
    db.refresh(repayment)
    return repayment


@app.get("/api/v1/admin/repayments/dashboard", response_model=RepaymentDashboardOut)
def repayment_dashboard(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view")
    today = date.today()
    week_end = today + timedelta(days=6)
    month_end = date(today.year + (today.month == 12), 1 if today.month == 12 else today.month + 1, 1)
    loans = list(db.scalars(select(Loan).where(Loan.status != "settled")).all())
    expected_today = expected_week = expected_month = overdue_amount = Decimal("0")
    partial_count = 0
    for loan in loans:
        for installment in loan.installments:
            _refresh_installment_status(installment, today)
            remaining = money(installment.principal_due + installment.interest_due + (installment.fee_due or 0) + (installment.penalty_due or 0) - installment.principal_paid - installment.interest_paid - (installment.fee_paid or 0) - (installment.penalty_paid or 0))
            due = date.fromisoformat(installment.due_date)
            if due == today: expected_today += remaining
            if today <= due <= week_end: expected_week += remaining
            if today <= due < month_end: expected_month += remaining
            if due < today and remaining > 0: overdue_amount += remaining
            if installment.status == "partially_paid": partial_count += 1
    confirmed_today = Decimal("0")
    for payment in db.scalars(select(Repayment).where(Repayment.status.in_(("confirmed", "posted")))):
        received_date = date.fromisoformat(payment.payment_date) if payment.payment_date else payment.received_at.date()
        if received_date == today:
            confirmed_today += payment.amount
    total_received = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.status.in_(("confirmed", "posted")))) or Decimal("0")
    pending = db.scalar(select(func.count(Repayment.id)).where(Repayment.status == "pending_verification")) or 0
    repayment_rows = []
    rows = db.execute(select(Repayment, Loan, User).join(Loan, Loan.id == Repayment.loan_id).join(User, User.id == Loan.customer_id).order_by(Repayment.received_at.desc()).limit(100)).all()
    for repayment, loan, customer in rows:
        profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == customer.id))
        product = db.get(LoanProduct, loan.product_id)
        repayment_rows.append(RepaymentDashboardRowOut(**_repayment_out(repayment).model_dump(), customer_name=f"{customer.first_name} {customer.last_name}".strip(), customer_reference=profile.customer_reference if profile else None, loan_reference=loan.reference, product_name=product.name if product else "Loan"))
    return RepaymentDashboardOut(expected_today=money(expected_today), confirmed_today=money(confirmed_today), shortfall_today=money(max(Decimal("0"), expected_today - confirmed_today)), expected_week=money(expected_week), expected_month=money(expected_month), total_received=money(total_received), principal_outstanding=money(sum((loan.principal_outstanding for loan in loans), Decimal("0"))), interest_outstanding=money(sum((loan.interest_outstanding for loan in loans), Decimal("0"))), portfolio_outstanding=money(sum((loan.principal_outstanding + loan.interest_outstanding for loan in loans), Decimal("0"))), overdue_amount=money(overdue_amount), pending_verification=pending, partial_installments=partial_count, unremitted_collections=Decimal("0"), repayments=repayment_rows)


@app.get("/api/v1/admin/repayments/loans/search", response_model=list[RepaymentLoanSearchOut])
def search_repayment_loans(q: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view")
    query = q.strip().lower()
    result = []
    for loan in db.scalars(select(Loan).where(Loan.status.in_(("active", "overdue"))).order_by(Loan.disbursed_at.desc()).limit(500)):
        customer = db.get(User, loan.customer_id)
        profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == loan.customer_id))
        product = db.get(LoanProduct, loan.product_id)
        haystack = " ".join([loan.reference, customer.email if customer else "", customer.phone if customer and customer.phone else "", f"{customer.first_name} {customer.last_name}" if customer else "", profile.customer_reference if profile and profile.customer_reference else "", product.name if product else ""]).lower()
        if query and query not in haystack: continue
        due_rows = []
        overdue = Decimal("0")
        for installment in loan.installments:
            _refresh_installment_status(installment)
            remaining = money(installment.principal_due + installment.interest_due + (installment.fee_due or 0) + (installment.penalty_due or 0) - installment.principal_paid - installment.interest_paid - (installment.fee_paid or 0) - (installment.penalty_paid or 0))
            if remaining > 0: due_rows.append((date.fromisoformat(installment.due_date), remaining))
            if date.fromisoformat(installment.due_date) < date.today(): overdue += remaining
        next_due = min(due_rows, default=(None, Decimal("0")), key=lambda item: item[0] or date.max)
        result.append(RepaymentLoanSearchOut(loan_id=loan.id, loan_reference=loan.reference, customer_id=loan.customer_id, customer_name=f"{customer.first_name} {customer.last_name}".strip() if customer else "Customer", customer_reference=profile.customer_reference if profile else None, product_name=product.name if product else "Loan", status=loan.status, principal=loan.principal, total_repayable=loan.total_repayable, principal_outstanding=loan.principal_outstanding, interest_outstanding=loan.interest_outstanding, outstanding_balance=money(loan.principal_outstanding + loan.interest_outstanding), next_repayment_date=next_due[0].isoformat() if next_due[0] else None, next_repayment_amount=next_due[1], overdue_amount=money(overdue)))
        if len(result) >= 25: break
    return result


@app.post("/api/v1/admin/repayments", response_model=RepaymentOut, status_code=201)
def admin_record_repayment(payload: RepaymentRecordIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.record", "collections.record", any_permission=True)
    loan = db.get(Loan, payload.loan_id)
    if not loan or loan.status not in {"active", "overdue"}:
        raise HTTPException(status_code=404, detail="Active loan not found")
    agent_id = payload.collection_agent_id
    if user.role == "collection_agent" or collection_profile(db, user.id):
        agent_id = ensure_collection_assignment(db, user, loan.id)
    duplicate = db.scalar(select(Repayment).where(Repayment.idempotency_key == payload.idempotency_key))
    if duplicate: return duplicate
    pending = payload.payment_method in {"bank_transfer", "pos", "agent_collection", "salary_deduction", "cheque", "online_payment"}
    repayment = Repayment(loan_id=loan.id, reference=f"RCP-{secrets.token_hex(6).upper()}", idempotency_key=payload.idempotency_key, amount=money(payload.amount), payment_method=payload.payment_method, payment_date=payload.payment_date, transaction_reference=payload.transaction_reference, narration=payload.narration, branch=payload.branch, collection_agent_id=agent_id, recorded_by_id=user.id, status="pending_verification" if pending else "confirmed", verification_status="pending" if pending else "confirmed")
    db.add(repayment)
    db.flush()
    if pending:
        audit(db, user.id, "loan.repayment.submitted", "repayment", str(repayment.id), "Awaiting payment verification")
    else:
        _confirm_repayment(db, repayment, user)
        _queue_repayment_receipt(db, repayment)
    db.commit()
    db.refresh(repayment)
    return repayment


@app.post("/api/v1/admin/repayments/{repayment_id}/verify", response_model=RepaymentOut)
def verify_repayment(repayment_id: int, payload: RepaymentVerificationIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.verify")
    repayment = db.get(Repayment, repayment_id)
    if not repayment: raise HTTPException(status_code=404, detail="Repayment not found")
    if repayment.status != "pending_verification": raise HTTPException(status_code=409, detail="Only pending repayments can be verified")
    if payload.action == "reject":
        repayment.status = "rejected"; repayment.verification_status = "rejected"; repayment.rejection_reason = payload.reason or "Payment could not be verified"; repayment.verified_by_id = user.id; repayment.verified_at = datetime.now(timezone.utc); audit(db, user.id, "loan.repayment.rejected", "repayment", str(repayment.id), repayment.rejection_reason)
    else:
        _confirm_repayment(db, repayment, user)
        _queue_repayment_receipt(db, repayment)
    db.commit(); db.refresh(repayment); return repayment


@app.post("/api/v1/admin/repayments/{repayment_id}/reverse", response_model=RepaymentOut)
def reverse_repayment(repayment_id: int, payload: RepaymentReversalIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.reverse")
    repayment = db.get(Repayment, repayment_id)
    if not repayment or repayment.status not in {"confirmed", "posted"}: raise HTTPException(status_code=404, detail="Posted repayment not found")
    if repayment.reversed_at: raise HTTPException(status_code=409, detail="Repayment has already been reversed")
    loan = db.get(Loan, repayment.loan_id)
    allocations = list(db.scalars(select(RepaymentAllocation).where(RepaymentAllocation.repayment_id == repayment.id)))
    for allocation in allocations:
        installment = db.get(LoanInstallment, allocation.installment_id) if allocation.installment_id else None
        if installment:
            installment.principal_paid = money(max(Decimal("0"), installment.principal_paid - allocation.principal_amount)); installment.interest_paid = money(max(Decimal("0"), installment.interest_paid - allocation.interest_amount)); installment.fee_paid = money(max(Decimal("0"), (installment.fee_paid or 0) - allocation.fee_amount)); installment.penalty_paid = money(max(Decimal("0"), (installment.penalty_paid or 0) - allocation.penalty_amount)); _refresh_installment_status(installment)
    if loan:
        loan.principal_outstanding = money(loan.principal_outstanding + repayment.principal_allocated); loan.interest_outstanding = money(loan.interest_outstanding + repayment.interest_allocated); loan.status = "active"
        settlement = db.scalar(select(LoanSettlement).where(LoanSettlement.loan_id == loan.id, LoanSettlement.status.in_(("settled", "completed"))).order_by(LoanSettlement.created_at.desc()))
        if settlement:
            settlement.status = "reopened"
            settlement.reopened_at = datetime.now(timezone.utc)
            settlement.reopened_reason = payload.reason
            audit(db, user.id, "loan.settlement.reopened", "loan_settlement", settlement.reference, payload.reason)
    unapplied = list(db.scalars(select(UnappliedCredit).where(UnappliedCredit.repayment_id == repayment.id, UnappliedCredit.status == "available")))
    for credit in unapplied:
        credit.status = "reversed"
    accounts = ledger_accounts(db)
    reversal_lines = []
    if repayment.principal_allocated:
        reversal_lines.append((accounts["loan_receivable"], repayment.principal_allocated, Decimal("0"), loan.id if loan else None))
    if repayment.interest_allocated:
        reversal_lines.append((accounts["interest_income"], repayment.interest_allocated, Decimal("0"), loan.id if loan else None))
    if repayment.fee_allocated:
        reversal_lines.append((accounts["fee_income"], repayment.fee_allocated, Decimal("0"), loan.id if loan else None))
    if repayment.penalty_allocated:
        reversal_lines.append((accounts["penalty_income"], repayment.penalty_allocated, Decimal("0"), loan.id if loan else None))
    if repayment.unallocated_amount:
        reversal_lines.append((accounts["unapplied_credit"], repayment.unallocated_amount, Decimal("0"), loan.id if loan else None))
    reversal_lines.append((accounts["cash"], Decimal("0"), repayment.amount, loan.id if loan else None))
    _post_financial_entry(db, source_type="repayment_reversal", source_id=str(repayment.id), description=f"Reversal of repayment {repayment.reference}", actor_id=user.id, lines=reversal_lines)
    repayment.status = "reversed"; repayment.verification_status = "reversed"; repayment.reversed_at = datetime.now(timezone.utc); repayment.reversal_reason = payload.reason
    audit(db, user.id, "loan.repayment.reversed", "repayment", str(repayment.id), payload.reason)
    db.commit(); db.refresh(repayment); return repayment


@app.get("/api/v1/admin/loans/{loan_id}/repayment-details", response_model=RepaymentDetailOut)
def repayment_details(loan_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view")
    loan = db.get(Loan, loan_id)
    if not loan: raise HTTPException(status_code=404, detail="Loan not found")
    customer = db.get(User, loan.customer_id); profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == loan.customer_id)); product = db.get(LoanProduct, loan.product_id)
    for installment in loan.installments: _refresh_installment_status(installment)
    repayments = list(db.scalars(select(Repayment).where(Repayment.loan_id == loan.id).order_by(Repayment.received_at.desc())))
    allocations = list(db.scalars(select(RepaymentAllocation).join(Repayment, Repayment.id == RepaymentAllocation.repayment_id).where(Repayment.loan_id == loan.id).order_by(RepaymentAllocation.created_at.desc())))
    allocation_out = [RepaymentAllocationOut(installment_id=item.installment_id, installment_number=db.get(LoanInstallment, item.installment_id).installment_number if item.installment_id else None, principal_amount=item.principal_amount, interest_amount=item.interest_amount, fee_amount=item.fee_amount, penalty_amount=item.penalty_amount) for item in allocations]
    credit = db.scalar(select(func.coalesce(func.sum(UnappliedCredit.amount - UnappliedCredit.amount_applied), 0)).where(UnappliedCredit.loan_id == loan.id, UnappliedCredit.status == "available")) or Decimal("0")
    overdue = sum((money(i.principal_due + i.interest_due + (i.fee_due or 0) + (i.penalty_due or 0) - i.principal_paid - i.interest_paid - (i.fee_paid or 0) - (i.penalty_paid or 0)) for i in loan.installments if date.fromisoformat(i.due_date) < date.today()), Decimal("0"))
    return RepaymentDetailOut(loan=LoanOut.model_validate(loan), customer={"id": customer.id if customer else loan.customer_id, "name": f"{customer.first_name} {customer.last_name}".strip() if customer else "Customer", "email": customer.email if customer else None, "phone": customer.phone if customer else None, "reference": profile.customer_reference if profile else None}, product={"id": product.id if product else loan.product_id, "name": product.name if product else "Loan"}, repayments=[_repayment_out(item) for item in repayments], allocations=allocation_out, unapplied_credit=money(credit), overdue_amount=money(overdue))


@app.get("/api/v1/admin/repayments/{repayment_id}/receipt")
def repayment_receipt(repayment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view", "collections.receipts.view", any_permission=True)
    repayment = db.get(Repayment, repayment_id)
    if not repayment or repayment.status not in {"confirmed", "posted"}: raise HTTPException(status_code=404, detail="Confirmed receipt not found")
    if collection_profile(db, user.id) and repayment.collection_agent_id != user.id:
        raise HTTPException(status_code=404, detail="Confirmed receipt not found")
    loan = db.get(Loan, repayment.loan_id); customer = db.get(User, loan.customer_id) if loan else None; product = db.get(LoanProduct, loan.product_id) if loan else None
    import pymupdf as fitz
    document = fitz.open(); page = document.new_page(width=595, height=842)
    lines = ["ATBRIDGE LOAN", "REPAYMENT RECEIPT", "", f"Receipt reference: {repayment.receipt_reference or repayment.reference}", f"Payment reference: {repayment.transaction_reference or repayment.reference}", f"Customer: {f'{customer.first_name} {customer.last_name}'.strip() if customer else 'Customer'}", f"Loan: {loan.reference if loan else repayment.loan_id}", f"Product: {product.name if product else 'Loan'}", f"Payment date: {repayment.payment_date}", f"Amount received: NGN {repayment.amount:,.2f}", f"Payment method: {repayment.payment_method.replace('_', ' ').title()}", f"Principal allocation: NGN {repayment.principal_allocated:,.2f}", f"Interest allocation: NGN {repayment.interest_allocated:,.2f}", f"Outstanding balance: NGN {(loan.principal_outstanding + loan.interest_outstanding) if loan else 0:,.2f}", "", "This receipt is issued for a confirmed repayment posting."]
    page.insert_textbox((55, 55, 540, 780), "\n".join(lines), fontsize=11, fontname="helv", lineheight=1.35)
    return Response(content=document.tobytes(), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=Atbridge-Receipt-{repayment.reference}.pdf"})


@app.get("/api/v1/admin/collections/receipts")
def collection_receipts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "collections.receipts.view")
    agent_ids = _collection_agent_ids(db, user)
    return [{"id": item.id, "reference": item.reference, "receipt_reference": item.receipt_reference, "amount": str(money(item.amount)), "payment_date": item.payment_date, "status": item.status, "loan_id": item.loan_id} for item in db.scalars(select(Repayment).where(Repayment.collection_agent_id.in_(agent_ids), Repayment.status.in_(("confirmed", "posted"))).order_by(Repayment.received_at.desc()).limit(500))]


@app.get("/api/v1/loans/{loan_id}/repayments/{repayment_id}/receipt")
def customer_repayment_receipt(loan_id: int, repayment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "customer" if user.role == "customer" else "admin")
    loan = db.get(Loan, loan_id)
    repayment = db.get(Repayment, repayment_id)
    if not loan or not repayment or repayment.loan_id != loan.id or (user.role == "customer" and loan.customer_id != user.id):
        raise HTTPException(status_code=404, detail="Repayment receipt not found")
    if user.role != "customer" and user.role not in {"super_admin", "administrator", "accountant", "collection_agent", "management", "recovery_officer"}:
        raise HTTPException(status_code=403, detail="Insufficient permission")
    if repayment.status not in {"confirmed", "posted"}:
        raise HTTPException(status_code=404, detail="A receipt is available only after payment verification")
    customer = db.get(User, loan.customer_id); product = db.get(LoanProduct, loan.product_id)
    import pymupdf as fitz
    document = fitz.open(); page = document.new_page(width=595, height=842)
    lines = ["ATBRIDGE LOAN", "REPAYMENT RECEIPT", "", f"Receipt reference: {repayment.receipt_reference or repayment.reference}", f"Payment reference: {repayment.transaction_reference or repayment.reference}", f"Customer: {f'{customer.first_name} {customer.last_name}'.strip() if customer else 'Customer'}", f"Loan: {loan.reference}", f"Product: {product.name if product else 'Loan'}", f"Payment date: {repayment.payment_date}", f"Amount received: NGN {repayment.amount:,.2f}", f"Principal allocation: NGN {repayment.principal_allocated:,.2f}", f"Interest allocation: NGN {repayment.interest_allocated:,.2f}", f"Outstanding balance: NGN {(loan.principal_outstanding + loan.interest_outstanding):,.2f}", "", "This receipt is issued for a confirmed repayment posting."]
    page.insert_textbox((55, 55, 540, 780), "\n".join(lines), fontsize=11, fontname="helv", lineheight=1.35)
    return Response(content=document.tobytes(), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=Atbridge-Receipt-{repayment.reference}.pdf"})


_BULK_PAYMENT_METHODS = {"cash", "bank_transfer", "pos", "agent_collection", "salary_deduction", "cheque", "online_payment", "other"}


def _xlsx_rows(content: bytes) -> list[list[str]]:
    """Read the simple tabular XLSX files produced by the supplied template without a new runtime dependency."""
    with zipfile.ZipFile(io.BytesIO(content)) as workbook:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in workbook.namelist():
            root = ET.fromstring(workbook.read("xl/sharedStrings.xml"))
            shared = ["".join(item.itertext()) for item in root.findall(".//{*}si")]
        sheet_name = "xl/worksheets/sheet1.xml"
        if sheet_name not in workbook.namelist():
            raise HTTPException(status_code=422, detail="The Excel workbook does not contain a first worksheet")
        root = ET.fromstring(workbook.read(sheet_name))
        result: list[list[str]] = []
        for row in root.findall(".//{*}sheetData/{*}row"):
            values: list[str] = []
            expected_column = 0
            for cell in row.findall("{*}c"):
                ref = cell.attrib.get("r", "A1")
                letters = "".join(character for character in ref if character.isalpha())
                column = 0
                for character in letters:
                    column = column * 26 + ord(character.upper()) - 64
                column -= 1
                while len(values) < column:
                    values.append("")
                cell_value = cell.find("{*}v")
                value = cell_value.text if cell_value is not None and cell_value.text is not None else ""
                if cell.attrib.get("t") == "s" and value.isdigit() and int(value) < len(shared):
                    value = shared[int(value)]
                values.append(value)
                expected_column = column + 1
            if values:
                result.append(values)
        return result


def _bulk_rows(content: bytes, filename: str) -> list[dict[str, str]]:
    if filename.lower().endswith(".xlsx"):
        rows = _xlsx_rows(content)
    else:
        try:
            decoded = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=422, detail="CSV files must be UTF-8 encoded") from exc
        rows = [list(item) for item in csv.reader(io.StringIO(decoded))]
    if not rows or not rows[0]:
        raise HTTPException(status_code=422, detail="The upload is empty")
    aliases = {
        "customer reference": "customer_reference", "customer_reference": "customer_reference", "customer ref": "customer_reference",
        "customer name": "customer_name", "loan reference": "loan_reference", "loan_reference": "loan_reference", "loan ref": "loan_reference",
        "payment amount": "amount", "amount": "amount", "payment date": "payment_date", "payment method": "payment_method",
        "transaction reference": "transaction_reference", "employer reference": "employer_reference", "agent reference": "agent_reference",
        "branch reference": "branch", "branch": "branch", "narration": "narration",
    }
    headers = [aliases.get(str(value).strip().lower().replace("-", " "), str(value).strip().lower().replace(" ", "_")) for value in rows[0]]
    if "loan_reference" not in headers or "amount" not in headers:
        raise HTTPException(status_code=422, detail="The file must contain Loan Reference and Payment Amount columns")
    result = []
    for values in rows[1:]:
        result.append({header: (values[index].strip() if index < len(values) and values[index] is not None else "") for index, header in enumerate(headers)})
    return result


def _validate_bulk_rows(db: Session, rows: list[dict[str, str]]) -> tuple[list[dict], list[dict]]:
    validated: list[dict] = []
    errors: list[dict] = []
    seen_references: set[str] = set()
    for row_number, raw in enumerate(rows, start=2):
        loan_reference = raw.get("loan_reference", "").strip()
        transaction_reference = raw.get("transaction_reference", "").strip() or None
        errors_for_row: list[str] = []
        try:
            amount = money(Decimal(raw.get("amount", "0").replace(",", "")))
            if amount <= 0:
                errors_for_row.append("Payment amount must be greater than zero")
        except Exception:
            amount = Decimal("0")
            errors_for_row.append("Payment amount is not a valid number")
        try:
            payment_date = date.fromisoformat(raw.get("payment_date", "").strip() or date.today().isoformat()).isoformat()
        except ValueError:
            payment_date = date.today().isoformat()
            errors_for_row.append("Payment date must be an ISO date (YYYY-MM-DD)")
        method = (raw.get("payment_method", "bank_transfer").strip().lower() or "bank_transfer").replace(" ", "_")
        if method not in _BULK_PAYMENT_METHODS:
            errors_for_row.append(f"Unsupported payment method: {method}")
        loan = db.scalar(select(Loan).where(Loan.reference == loan_reference)) if loan_reference else None
        customer = db.get(User, loan.customer_id) if loan else None
        profile = db.scalar(select(CustomerProfile).where(CustomerProfile.customer_id == customer.id)) if False else (db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == customer.id)) if customer else None)
        if not loan:
            errors_for_row.append("Loan reference was not found")
        elif loan.status not in {"active", "overdue"}:
            errors_for_row.append("Only active loans can receive bulk repayments")
        customer_reference = raw.get("customer_reference", "").strip() or None
        if customer_reference and (not profile or profile.customer_reference != customer_reference):
            errors_for_row.append("Customer reference does not match the loan owner")
        duplicate = False
        if transaction_reference:
            duplicate = transaction_reference in seen_references or bool(db.scalar(select(Repayment.id).where(Repayment.transaction_reference == transaction_reference)))
            if duplicate:
                errors_for_row.append("Transaction reference already exists in this file or ledger")
            seen_references.add(transaction_reference)
        item = {**raw, "row_number": row_number, "loan_id": loan.id if loan else None, "customer_id": customer.id if customer else None, "amount": amount, "payment_date": payment_date, "payment_method": method, "transaction_reference": transaction_reference, "status": "invalid" if errors_for_row else "valid", "error_message": "; ".join(errors_for_row) or None}
        validated.append(item)
        if errors_for_row:
            errors.append({"row_number": row_number, "loan_reference": loan_reference, "message": "; ".join(errors_for_row)})
    return validated, errors


def _bulk_summary(rows: list[dict]) -> dict:
    valid = [row for row in rows if row["status"] == "valid"]
    invalid = [row for row in rows if row["status"] != "valid"]
    return {"total_rows": len(rows), "valid_rows": len(valid), "invalid_rows": len(invalid), "duplicate_rows": sum("already exists" in (row.get("error_message") or "") for row in invalid), "total_amount": str(money(sum((row["amount"] for row in rows), Decimal("0")))), "valid_amount": str(money(sum((row["amount"] for row in valid), Decimal("0")))), "errors": [{"row_number": row["row_number"], "loan_reference": row.get("loan_reference", ""), "message": row.get("error_message", "")} for row in invalid]}


@app.get("/api/v1/admin/repayments/import-template")
def repayment_import_template(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.import")
    columns = ["Customer Reference", "Customer Name", "Loan Reference", "Payment Amount", "Payment Date", "Payment Method", "Transaction Reference", "Employer Reference", "Agent Reference", "Branch Reference", "Narration"]
    content = io.StringIO()
    writer = csv.writer(content)
    writer.writerow(columns)
    writer.writerow(["ATB-CUS-000001", "Example Customer", "ATL-000001", "50000.00", date.today().isoformat(), "bank_transfer", "BANK-REFERENCE-001", "EMP-001", "AGENT-001", "LAGOS", "Monthly repayment"])
    return Response(content=content.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=atbridge-repayment-import-template.csv"})


@app.post("/api/v1/admin/repayments/imports/preview")
async def preview_repayment_import(file: UploadFile = File(...), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.import")
    content = await file.read()
    rows = _bulk_rows(content, file.filename or "repayments.csv")
    validated, _ = _validate_bulk_rows(db, rows)
    return {"filename": file.filename, **_bulk_summary(validated), "rows": [{"row_number": row["row_number"], "loan_reference": row.get("loan_reference"), "amount": str(row["amount"]), "status": row["status"], "error_message": row.get("error_message")} for row in validated]}


@app.post("/api/v1/admin/repayments/imports", status_code=201)
async def create_repayment_import(file: UploadFile = File(...), branch: str | None = Form(default=None), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.import")
    filename = file.filename or "repayments.csv"
    content = await file.read()
    validated, _ = _validate_bulk_rows(db, _bulk_rows(content, filename))
    summary = _bulk_summary(validated)
    batch = RepaymentImport(reference=f"IMP-{secrets.token_hex(5).upper()}", filename=filename, file_type="xlsx" if filename.lower().endswith(".xlsx") else "csv", branch=branch, status="validated" if summary["valid_rows"] else "failed", total_rows=summary["total_rows"], valid_rows=summary["valid_rows"], invalid_rows=summary["invalid_rows"], duplicate_rows=summary["duplicate_rows"], total_amount=Decimal(summary["total_amount"]), valid_amount=Decimal(summary["valid_amount"]), error_report_json=json.dumps(summary["errors"]), created_by_id=user.id)
    db.add(batch)
    db.flush()
    for row in validated:
        db.add(RepaymentImportRow(import_id=batch.id, row_number=row["row_number"], customer_reference=row.get("customer_reference"), loan_reference=row.get("loan_reference", ""), loan_id=row.get("loan_id"), customer_id=row.get("customer_id"), amount=row["amount"], payment_date=row["payment_date"], payment_method=row["payment_method"], transaction_reference=row.get("transaction_reference"), employer_reference=row.get("employer_reference"), agent_reference=row.get("agent_reference"), branch=row.get("branch") or branch, narration=row.get("narration", ""), status=row["status"], error_message=row.get("error_message")))
    audit(db, user.id, "repayment.bulk_import.created", "repayment_import", str(batch.id), f"{filename}: {summary['valid_rows']} valid, {summary['invalid_rows']} invalid")
    db.commit()
    return {"id": batch.id, "reference": batch.reference, "filename": batch.filename, "status": batch.status, **summary}


def _repayment_import_out(db: Session, batch: RepaymentImport) -> dict:
    creator = db.get(User, batch.created_by_id)
    return {"id": batch.id, "reference": batch.reference, "filename": batch.filename, "file_type": batch.file_type, "branch": batch.branch, "status": batch.status, "total_rows": batch.total_rows, "valid_rows": batch.valid_rows, "invalid_rows": batch.invalid_rows, "duplicate_rows": batch.duplicate_rows, "posted_rows": batch.posted_rows, "total_amount": str(money(batch.total_amount)), "valid_amount": str(money(batch.valid_amount)), "uploaded_by": f"{creator.first_name} {creator.last_name}".strip() if creator else "Unknown", "created_at": batch.created_at.isoformat(), "errors": json.loads(batch.error_report_json or "[]")}


@app.get("/api/v1/admin/repayments/imports")
def list_repayment_imports(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.import")
    return [_repayment_import_out(db, item) for item in db.scalars(select(RepaymentImport).order_by(RepaymentImport.created_at.desc()).limit(100))]


@app.get("/api/v1/admin/repayments/imports/{import_id}")
def repayment_import_detail(import_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.import")
    batch = db.get(RepaymentImport, import_id)
    if not batch:
        raise HTTPException(status_code=404, detail="Import batch not found")
    output = _repayment_import_out(db, batch)
    output["rows"] = [{"row_number": row.row_number, "loan_reference": row.loan_reference, "amount": str(money(row.amount)), "payment_method": row.payment_method, "transaction_reference": row.transaction_reference, "status": row.status, "error_message": row.error_message, "repayment_id": row.repayment_id} for row in db.scalars(select(RepaymentImportRow).where(RepaymentImportRow.import_id == batch.id).order_by(RepaymentImportRow.row_number))]
    return output


@app.post("/api/v1/admin/repayments/imports/{import_id}/post")
def post_repayment_import(import_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.confirm_import")
    batch = db.get(RepaymentImport, import_id)
    if not batch:
        raise HTTPException(status_code=404, detail="Import batch not found")
    if batch.status in {"processing", "completed"}:
        raise HTTPException(status_code=409, detail="This import has already been processed")
    rows = list(db.scalars(select(RepaymentImportRow).where(RepaymentImportRow.import_id == batch.id, RepaymentImportRow.status == "valid", RepaymentImportRow.repayment_id.is_(None))))
    for row in rows:
        if row.transaction_reference and db.scalar(select(Repayment.id).where(Repayment.transaction_reference == row.transaction_reference)):
            row.status = "duplicate"
            row.error_message = "Transaction reference already exists"
            continue
        repayment = Repayment(loan_id=row.loan_id, reference=f"RCP-{secrets.token_hex(6).upper()}", idempotency_key=f"{batch.reference}-{row.row_number}", amount=row.amount, payment_method=row.payment_method, payment_date=row.payment_date or date.today().isoformat(), transaction_reference=row.transaction_reference, narration=f"Bulk import {batch.reference}. {row.narration}".strip(), branch=row.branch or batch.branch, recorded_by_id=user.id, status="pending_verification", verification_status="pending")
        db.add(repayment)
        db.flush()
        row.repayment_id = repayment.id
        row.status = "pending_verification"
        batch.posted_rows += 1
    batch.status = "awaiting_verification" if batch.posted_rows else "failed"
    batch.processed_at = datetime.now(timezone.utc)
    audit(db, user.id, "repayment.bulk_import.posted", "repayment_import", str(batch.id), f"Created {batch.posted_rows} pending repayment records")
    db.commit()
    return _repayment_import_out(db, batch)


@app.get("/api/v1/admin/repayments/collection-agents")
def collection_agents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view", "collections.agents.view", any_permission=True)
    scoped_ids = collection_scope_ids(db, user)
    query = select(User).where(User.role != "customer", User.is_active.is_(True)).order_by(User.first_name, User.last_name)
    agents = []
    for agent in db.scalars(query):
        profile = db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.user_id == agent.id))
        if not profile and agent.role != "collection_agent":
            continue
        if scoped_ids is not None and agent.id not in scoped_ids:
            continue
        agents.append(collection_agent_payload(db, agent))
    return agents


@app.get("/api/v1/admin/repayments/daily-collections")
def daily_collections(collection_date: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view", "collections.customers.view", any_permission=True)
    scoped_ids = collection_scope_ids(db, user)
    target = collection_date or date.today().isoformat()
    output = []
    for assignment in db.scalars(select(CollectionAssignment).where(CollectionAssignment.status == "active").order_by(CollectionAssignment.agent_id, CollectionAssignment.id)):
        if scoped_ids is not None and assignment.agent_id not in scoped_ids:
            continue
        agent = db.get(User, assignment.agent_id); loan = db.get(Loan, assignment.loan_id) if assignment.loan_id else None
        expected = assignment.expected_amount
        if loan:
            installment = db.scalar(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id, LoanInstallment.due_date == target))
            if installment:
                expected = money(installment.principal_due + installment.interest_due + (installment.fee_due or 0) + (installment.penalty_due or 0) - installment.principal_paid - installment.interest_paid - (installment.fee_paid or 0) - installment.penalty_paid)
        actual = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.collection_agent_id == assignment.agent_id, Repayment.loan_id == assignment.loan_id, Repayment.payment_date == target, Repayment.status.in_(("confirmed", "posted")))) or Decimal("0")
        output.append({"assignment_id": assignment.id, "date": target, "agent_id": assignment.agent_id, "agent_name": f"{agent.first_name} {agent.last_name}".strip() if agent else "Agent", "loan_id": loan.id if loan else None, "loan_reference": loan.reference if loan else None, "expected_amount": str(money(expected)), "actual_amount": str(money(actual)), "shortfall": str(money(max(Decimal("0"), expected - actual))), "status": "collected" if actual >= expected and expected > 0 else ("partial" if actual > 0 else "missed")})
    return {"date": target, "collections": output, "expected_total": str(money(sum((Decimal(item["expected_amount"]) for item in output), Decimal("0")))), "actual_total": str(money(sum((Decimal(item["actual_amount"]) for item in output), Decimal("0"))))}


@app.post("/api/v1/admin/repayments/collection-agents", status_code=201)
def create_collection_agent(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.manage_agents", "collections.agents.create", any_permission=True)
    staff_id = payload.get("user_id")
    agent = db.get(User, staff_id) if staff_id else None
    # Keep the legacy supervisor screen compatible while still enforcing the
    # unified-account rule: an email may identify an existing staff account,
    # but this endpoint never creates a user or stores a second password.
    if not agent and payload.get("email"):
        agent = db.scalar(select(User).where(User.email == str(payload["email"]).strip().lower()))
    if not agent or agent.role == "customer":
        raise HTTPException(status_code=422, detail="Select an existing staff account. Collection responsibilities do not create a second login.")
    if db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.user_id == agent.id)):
        raise HTTPException(status_code=409, detail="This staff account is already linked to a collection profile")
    reference = str(payload.get("agent_reference") or f"ATB-AGT-{secrets.randbelow(1_000_000):06d}").strip()
    if db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.agent_reference == reference)):
        raise HTTPException(status_code=409, detail="Agent reference already exists")
    branches = payload.get("authorized_branches") if isinstance(payload.get("authorized_branches"), list) else []
    profile = CollectionAgentProfile(user_id=agent.id, agent_reference=reference, branch=payload.get("branch"), authorized_branches_json=json.dumps([str(item).strip() for item in branches if str(item).strip()]), supervisor_id=payload.get("supervisor_id"), is_active=True)
    db.add(profile)
    role = db.scalar(select(Role).where(Role.code == "collection_agent"))
    if role and not db.scalar(select(UserRole).where(UserRole.user_id == agent.id, UserRole.role_id == role.id)):
        db.add(UserRole(user_id=agent.id, role_id=role.id, assigned_by_id=user.id))
    audit(db, user.id, "collection.agent.linked", "collection_agent_profile", reference, f"Existing staff account {agent.id} linked")
    db.commit()
    db.refresh(agent)
    return collection_agent_payload(db, agent)


@app.get("/api/v1/admin/collections/eligible-staff")
def eligible_collection_staff(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.manage_agents", "collections.agents.create", any_permission=True)
    rows = []
    for item in db.scalars(select(User).where(User.role != "customer", User.is_active.is_(True)).order_by(User.first_name, User.last_name)):
        profile = db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.user_id == item.id))
        if profile:
            continue
        rows.append({"id": item.id, "name": f"{item.first_name} {item.last_name}".strip(), "email": item.email, "phone": item.phone, "role": item.role})
    return rows


@app.patch("/api/v1/admin/collections/agents/{agent_id}")
def update_collection_agent(agent_id: int, payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.manage_agents", "collections.agents.update", any_permission=True)
    agent = db.get(User, agent_id)
    profile = db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.user_id == agent_id))
    if not agent or not profile:
        raise HTTPException(status_code=404, detail="Collection agent profile not found")
    if "branch" in payload:
        profile.branch = payload.get("branch")
    if isinstance(payload.get("authorized_branches"), list):
        profile.authorized_branches_json = json.dumps([str(item).strip() for item in payload["authorized_branches"] if str(item).strip()])
    if "supervisor_id" in payload:
        profile.supervisor_id = payload.get("supervisor_id")
    if "is_active" in payload:
        profile.is_active = bool(payload["is_active"])
    audit(db, user.id, "collection.agent.updated", "collection_agent_profile", str(profile.id))
    db.commit()
    return collection_agent_payload(db, agent)


@app.get("/api/v1/admin/repayments/assignments")
def list_collection_assignments(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view", "collections.customers.view", any_permission=True)
    scoped_ids = collection_scope_ids(db, user)
    output = []
    for assignment in db.scalars(select(CollectionAssignment).order_by(CollectionAssignment.assigned_at.desc()).limit(200)):
        if scoped_ids is not None and assignment.agent_id not in scoped_ids:
            continue
        agent = db.get(User, assignment.agent_id); loan = db.get(Loan, assignment.loan_id) if assignment.loan_id else None; customer = db.get(User, assignment.customer_id) if assignment.customer_id else (db.get(User, loan.customer_id) if loan else None)
        output.append({"id": assignment.id, "agent_id": assignment.agent_id, "agent_name": f"{agent.first_name} {agent.last_name}".strip() if agent else "Agent", "customer_id": customer.id if customer else None, "customer_name": f"{customer.first_name} {customer.last_name}".strip() if customer else None, "loan_id": loan.id if loan else None, "loan_reference": loan.reference if loan else None, "branch": assignment.branch, "collection_area": assignment.collection_area, "expected_amount": str(money(assignment.expected_amount)), "status": assignment.status, "assigned_at": assignment.assigned_at.isoformat()})
    return output


@app.post("/api/v1/admin/repayments/assignments", status_code=201)
def create_collection_assignment(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.manage_agents", "collections.agents.assign", any_permission=True)
    agent = db.get(User, payload.get("agent_id"))
    agent_profile = db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.user_id == payload.get("agent_id"), CollectionAgentProfile.is_active.is_(True)))
    loan = db.get(Loan, payload.get("loan_id")) if payload.get("loan_id") else None
    customer = db.get(User, payload.get("customer_id")) if payload.get("customer_id") else (db.get(User, loan.customer_id) if loan else None)
    if not agent or (agent.role != "collection_agent" and not agent_profile) or not agent.is_active or (agent_profile and not agent_profile.is_active):
        raise HTTPException(status_code=422, detail="Select an active staff member with collection responsibility")
    if not loan and not customer:
        raise HTTPException(status_code=422, detail="Select a customer or loan")
    if loan and loan.status not in {"active", "overdue"}:
        raise HTTPException(status_code=422, detail="Only active loans can be assigned")
    if loan and db.scalar(select(CollectionAssignment.id).where(CollectionAssignment.loan_id == loan.id, CollectionAssignment.status == "active")):
        raise HTTPException(status_code=409, detail="This loan already has an active collection assignment")
    assignment = CollectionAssignment(agent_id=agent.id, customer_id=customer.id if customer else None, loan_id=loan.id if loan else None, branch=payload.get("branch"), collection_area=payload.get("collection_area"), expected_amount=money(Decimal(str(payload.get("expected_amount", "0")))), status="active", assigned_by_id=user.id, effective_date=payload.get("effective_date") or date.today().isoformat())
    db.add(assignment)
    audit(db, user.id, "collection.assignment.created", "collection_assignment", None, f"Agent {agent.id} assigned to loan {loan.id if loan else 'customer ' + str(customer.id)}")
    db.commit(); db.refresh(assignment)
    return {"id": assignment.id, "status": assignment.status}


@app.get("/api/v1/admin/repayments/agent-remittances")
def list_agent_remittances(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view", "collections.remittances.view", any_permission=True)
    scoped_ids = collection_scope_ids(db, user)
    output = []
    for item in db.scalars(select(AgentRemittance).order_by(AgentRemittance.created_at.desc()).limit(200)):
        if scoped_ids is not None and item.agent_id not in scoped_ids:
            continue
        agent = db.get(User, item.agent_id)
        output.append({"id": item.id, "reference": item.reference, "agent_id": item.agent_id, "agent_name": f"{agent.first_name} {agent.last_name}".strip() if agent else "Agent", "amount_remitted": str(money(item.amount_remitted)), "total_collections": str(money(item.total_collections)), "discrepancy_amount": str(money(item.discrepancy_amount)), "remittance_date": item.remittance_date, "status": item.status, "transaction_reference": item.transaction_reference})
    return output


@app.post("/api/v1/admin/repayments/agent-remittances", status_code=201)
def create_agent_remittance(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.record_remittance", "collections.remittances.create", any_permission=True)
    target_agent_id = payload.get("agent_id") or user.id
    agent = db.get(User, target_agent_id)
    profile = db.scalar(select(CollectionAgentProfile).where(CollectionAgentProfile.user_id == target_agent_id, CollectionAgentProfile.is_active.is_(True)))
    if not agent or (agent.role != "collection_agent" and not profile):
        raise HTTPException(status_code=422, detail="Select a staff member with collection responsibility")
    if target_agent_id != user.id and not has_permission(db, user, "collections.agents.view") and user.role not in {"super_admin", "administrator"}:
        raise HTTPException(status_code=403, detail="You may only submit your own remittance")
    amount = money(Decimal(str(payload.get("amount_remitted", "0"))))
    if amount <= 0:
        raise HTTPException(status_code=422, detail="Amount remitted must be greater than zero")
    start = payload.get("collection_period_start") or date.today().isoformat(); end = payload.get("collection_period_end") or start
    total = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.collection_agent_id == agent.id, Repayment.payment_method == "agent_collection", Repayment.status.in_(("confirmed", "posted")), Repayment.payment_date >= start, Repayment.payment_date <= end)) or Decimal("0")
    prior = db.scalar(select(func.coalesce(func.sum(AgentRemittance.amount_remitted), 0)).where(AgentRemittance.agent_id == agent.id, AgentRemittance.collection_period_start == start, AgentRemittance.collection_period_end == end, AgentRemittance.status.in_(("pending", "submitted", "under_review", "verified", "reconciled")))) or Decimal("0")
    if amount + prior > total:
        raise HTTPException(status_code=422, detail=f"Remittance exceeds unremitted agent collections. Available: {money(max(Decimal('0'), total - prior))}")
    item = AgentRemittance(reference=f"ARM-{secrets.token_hex(5).upper()}", agent_id=agent.id, branch=payload.get("branch"), collection_period_start=start, collection_period_end=end, total_collections=money(total), amount_remitted=amount, remittance_date=payload.get("remittance_date") or date.today().isoformat(), payment_method=payload.get("payment_method", "bank_transfer"), receiving_account=payload.get("receiving_account"), transaction_reference=payload.get("transaction_reference"), discrepancy_amount=money(total - prior - amount), notes=payload.get("notes", ""), created_by_id=user.id, status="submitted")
    db.add(item); audit(db, user.id, "collection.agent_remittance.created", "agent_remittance", None, item.reference); db.commit(); db.refresh(item)
    return {"id": item.id, "reference": item.reference, "status": item.status, "total_collections": str(item.total_collections), "amount_remitted": str(item.amount_remitted), "discrepancy_amount": str(item.discrepancy_amount)}


@app.post("/api/v1/admin/repayments/agent-remittances/{remittance_id}/verify")
def verify_agent_remittance(remittance_id: int, payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.verify_remittance", "collections.remittances.verify", any_permission=True)
    item = db.get(AgentRemittance, remittance_id)
    if not item: raise HTTPException(status_code=404, detail="Agent remittance not found")
    if item.agent_id == user.id:
        raise HTTPException(status_code=403, detail="An agent cannot verify or reconcile their own remittance")
    if item.status not in {"pending", "submitted", "under_review"}:
        raise HTTPException(status_code=409, detail="This remittance has already been processed")
    item.status = "verified" if payload.get("action", "verify") == "verify" else "rejected"; item.verified_by_id = user.id; item.verified_at = datetime.now(timezone.utc); audit(db, user.id, "collection.agent_remittance.verified", "agent_remittance", str(item.id), item.status); db.commit()
    return {"id": item.id, "status": item.status}


def _collection_agent_ids(db: Session, user: User) -> list[int]:
    scoped = collection_scope_ids(db, user)
    if scoped is not None:
        return scoped
    ids = [item.user_id for item in db.scalars(select(CollectionAgentProfile).where(CollectionAgentProfile.is_active.is_(True)))]
    ids.extend(item.id for item in db.scalars(select(User).where(User.role == "collection_agent", User.is_active.is_(True))) if item.id not in ids)
    return ids


@app.get("/api/v1/admin/collections/dashboard")
def collection_dashboard(user: User = Depends(current_user), db: Session = Depends(get_db), collection_date: str | None = None):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "collections.dashboard.view")
    agent_ids = _collection_agent_ids(db, user)
    target = collection_date or date.today().isoformat()
    assignments = list(db.scalars(select(CollectionAssignment).where(CollectionAssignment.status == "active", CollectionAssignment.agent_id.in_(agent_ids)).order_by(CollectionAssignment.assigned_at.desc()))) if agent_ids else []
    expected_today = Decimal("0")
    for assignment in assignments:
        if not assignment.loan_id:
            expected_today += money(assignment.expected_amount)
            continue
        installment = db.scalar(select(LoanInstallment).where(LoanInstallment.loan_id == assignment.loan_id, LoanInstallment.due_date == target))
        if installment:
            expected_today += money(installment.principal_due + installment.interest_due + (installment.fee_due or 0) + (installment.penalty_due or 0) - installment.principal_paid - installment.interest_paid - (installment.fee_paid or 0) - installment.penalty_paid)
    confirmed_today = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.collection_agent_id.in_(agent_ids), Repayment.payment_method == "agent_collection", Repayment.payment_date == target, Repayment.status.in_(("confirmed", "posted")))) or Decimal("0") if agent_ids else Decimal("0")
    pending = int(db.scalar(select(func.count(Repayment.id)).where(Repayment.collection_agent_id.in_(agent_ids), Repayment.status == "pending_verification")) or 0) if agent_ids else 0
    week_start = date.fromisoformat(target) - timedelta(days=date.fromisoformat(target).weekday())
    month_start = date.fromisoformat(target).replace(day=1)
    week_total = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.collection_agent_id.in_(agent_ids), Repayment.payment_method == "agent_collection", Repayment.status.in_(("confirmed", "posted")), Repayment.payment_date >= week_start.isoformat(), Repayment.payment_date <= target)) or Decimal("0") if agent_ids else Decimal("0")
    month_total = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.collection_agent_id.in_(agent_ids), Repayment.payment_method == "agent_collection", Repayment.status.in_(("confirmed", "posted")), Repayment.payment_date >= month_start.isoformat(), Repayment.payment_date <= target)) or Decimal("0") if agent_ids else Decimal("0")
    remitted = db.scalar(select(func.coalesce(func.sum(AgentRemittance.amount_remitted), 0)).where(AgentRemittance.agent_id.in_(agent_ids), AgentRemittance.status.in_(("verified", "reconciled")))) or Decimal("0") if agent_ids else Decimal("0")
    custody_total = db.scalar(select(func.coalesce(func.sum(Repayment.amount), 0)).where(Repayment.collection_agent_id.in_(agent_ids), Repayment.payment_method == "agent_collection", Repayment.status.in_(("confirmed", "posted")))) or Decimal("0") if agent_ids else Decimal("0")
    pending_remittances = int(db.scalar(select(func.count(AgentRemittance.id)).where(AgentRemittance.agent_id.in_(agent_ids), AgentRemittance.status.in_(("pending", "submitted", "under_review")))) or 0) if agent_ids else 0
    return {"date": target, "assigned_customers": len({item.customer_id for item in assignments if item.customer_id}), "assigned_loans": len({item.loan_id for item in assignments if item.loan_id}), "expected_today": str(money(expected_today)), "actual_today": str(money(confirmed_today)), "outstanding_today": str(money(max(Decimal("0"), expected_today - confirmed_today))), "pending_verifications": pending, "collections_this_week": str(money(week_total)), "collections_this_month": str(money(month_total)), "unremitted_funds": str(money(max(Decimal("0"), custody_total - remitted))), "pending_remittances": pending_remittances, "verified_remittances": str(money(remitted)), "performance_percent": str(money((confirmed_today / expected_today * Decimal("100")) if expected_today else Decimal("0")))}


@app.get("/api/v1/admin/collections/assigned-customers")
def assigned_collection_customers(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "collections.customers.view")
    agent_ids = _collection_agent_ids(db, user)
    output = []
    for assignment in db.scalars(select(CollectionAssignment).where(CollectionAssignment.status == "active", CollectionAssignment.agent_id.in_(agent_ids)).order_by(CollectionAssignment.assigned_at.desc())):
        loan = db.get(Loan, assignment.loan_id) if assignment.loan_id else None
        customer = db.get(User, assignment.customer_id or (loan.customer_id if loan else None))
        if not customer:
            continue
        profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == customer.id))
        product = db.get(LoanProduct, loan.product_id) if loan else None
        due = db.scalar(select(LoanInstallment).where(LoanInstallment.loan_id == loan.id, LoanInstallment.status.in_(("due_today", "overdue", "partially_paid"))).order_by(LoanInstallment.due_date)) if loan else None
        due_amount = money(due.principal_due + due.interest_due + (due.fee_due or 0) + (due.penalty_due or 0) - due.principal_paid - due.interest_paid - (due.fee_paid or 0) - (due.penalty_paid or 0)) if due else money(assignment.expected_amount)
        output.append({"assignment_id": assignment.id, "customer_id": customer.id, "customer_name": f"{customer.first_name} {customer.last_name}".strip(), "customer_reference": profile.customer_reference if profile else f"CUS-{customer.id}", "phone": customer.phone, "loan_id": loan.id if loan else None, "loan_reference": loan.reference if loan else None, "loan_product": product.name if product else None, "repayment_frequency": loan.repayment_frequency if loan else None, "outstanding_balance": str(money((loan.principal_outstanding + loan.interest_outstanding) if loan else 0)), "next_repayment_date": due.due_date if due else None, "amount_due": str(due_amount), "overdue_amount": str(due_amount if due and due.status == "overdue" else Decimal("0")), "collection_status": due.status if due else "pending", "branch": assignment.branch})
    return output


@app.get("/api/v1/admin/collections/history")
def collection_history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "collections.history.view")
    agent_ids = _collection_agent_ids(db, user)
    output = []
    for repayment in db.scalars(select(Repayment).where(Repayment.collection_agent_id.in_(agent_ids)).order_by(Repayment.received_at.desc()).limit(500)):
        loan = db.get(Loan, repayment.loan_id); customer = db.get(User, loan.customer_id) if loan else None
        output.append({"id": repayment.id, "reference": repayment.reference, "customer_name": f"{customer.first_name} {customer.last_name}".strip() if customer else "Customer", "loan_reference": loan.reference if loan else None, "amount": str(money(repayment.amount)), "payment_method": repayment.payment_method, "payment_date": repayment.payment_date, "status": repayment.status, "verification_status": repayment.verification_status, "receipt_reference": repayment.receipt_reference})
    return output


@app.get("/api/v1/admin/repayments/employer-remittances")
def list_employer_remittances(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.view")
    return [{"id": item.id, "reference": item.reference, "employer_reference": item.employer_reference, "amount_received": str(money(item.amount_received)), "amount_allocated": str(money(item.amount_allocated)), "unallocated_amount": str(money(item.unallocated_amount)), "remittance_date": item.remittance_date, "status": item.status, "transaction_reference": item.transaction_reference} for item in db.scalars(select(EmployerRemittance).order_by(EmployerRemittance.created_at.desc()).limit(200))]


@app.post("/api/v1/admin/repayments/employer-remittances", status_code=201)
def create_employer_remittance(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.record_remittance")
    employer = str(payload.get("employer_reference", "")).strip(); amount = money(Decimal(str(payload.get("amount_received", "0"))))
    if not employer or amount <= 0: raise HTTPException(status_code=422, detail="Employer reference and positive amount are required")
    item = EmployerRemittance(reference=f"ERM-{secrets.token_hex(5).upper()}", employer_reference=employer, branch=payload.get("branch"), remittance_date=payload.get("remittance_date") or date.today().isoformat(), amount_received=amount, transaction_reference=payload.get("transaction_reference"), notes=payload.get("notes", ""), created_by_id=user.id)
    item.unallocated_amount = amount
    db.add(item); audit(db, user.id, "collection.employer_remittance.created", "employer_remittance", None, item.reference); db.commit(); db.refresh(item)
    return {"id": item.id, "reference": item.reference, "status": item.status, "unallocated_amount": str(item.unallocated_amount)}


@app.get("/api/v1/admin/repayments/reconciliation")
def repayment_reconciliation_dashboard(user: User = Depends(current_user), db: Session = Depends(get_db), channel: str | None = None):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.reconcile_funds")
    query = select(Repayment).where(Repayment.status.in_(("confirmed", "posted")))
    if channel: query = query.where(Repayment.payment_method == channel)
    repayments = list(db.scalars(query))
    records = list(db.scalars(select(RepaymentReconciliation).order_by(RepaymentReconciliation.created_at.desc()).limit(100)))
    confirmed = sum((item.amount for item in repayments), Decimal("0")); reconciled = sum((item.matched_amount for item in records), Decimal("0"))
    return {"total_recorded": str(money(confirmed)), "total_reconciled": str(money(reconciled)), "unreconciled": str(money(max(Decimal("0"), confirmed - reconciled))), "records": [{"id": item.id, "reference": item.reference, "channel": item.channel, "period_start": item.period_start, "period_end": item.period_end, "expected_amount": str(money(item.expected_amount)), "received_amount": str(money(item.received_amount)), "matched_amount": str(money(item.matched_amount)), "unmatched_amount": str(money(item.unmatched_amount)), "status": item.status} for item in records]}


@app.post("/api/v1/admin/repayments/reconciliation", status_code=201)
def create_repayment_reconciliation(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.reconcile_funds")
    expected = money(Decimal(str(payload.get("expected_amount", "0")))); received = money(Decimal(str(payload.get("received_amount", "0")))); matched = money(Decimal(str(payload.get("matched_amount", received))))
    if min(expected, received, matched) < 0 or matched > received: raise HTTPException(status_code=422, detail="Reconciliation amounts are inconsistent")
    item = RepaymentReconciliation(reference=f"REC-{secrets.token_hex(5).upper()}", channel=payload.get("channel", "bank_transfer"), branch=payload.get("branch"), receiving_account=payload.get("receiving_account"), period_start=payload.get("period_start") or date.today().isoformat(), period_end=payload.get("period_end") or date.today().isoformat(), expected_amount=expected, received_amount=received, matched_amount=matched, unmatched_amount=money(received - matched), status="reconciled" if received == matched else ("discrepancy_identified" if received != expected else "partially_reconciled"), notes=payload.get("notes", ""), created_by_id=user.id)
    db.add(item); audit(db, user.id, "repayment.reconciliation.created", "repayment_reconciliation", None, item.reference); db.commit(); db.refresh(item)
    return {"id": item.id, "reference": item.reference, "status": item.status, "unmatched_amount": str(item.unmatched_amount)}


@app.get("/api/v1/admin/repayments/reports/collections")
def repayment_collection_report(user: User = Depends(current_user), db: Session = Depends(get_db), report: str = "summary", start_date: str | None = None, end_date: str | None = None, format: str = "json"):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.reports")
    query = select(Repayment).where(Repayment.status.in_(("confirmed", "posted")))
    if start_date: query = query.where(Repayment.payment_date >= start_date)
    if end_date: query = query.where(Repayment.payment_date <= end_date)
    rows = list(db.scalars(query)); total = sum((row.amount for row in rows), Decimal("0")); principal = sum((row.principal_allocated for row in rows), Decimal("0")); interest = sum((row.interest_allocated for row in rows), Decimal("0"))
    by_method = {}
    for row in rows: by_method[row.payment_method] = by_method.get(row.payment_method, Decimal("0")) + row.amount
    if format.lower() == "csv":
        content = io.StringIO(); writer = csv.writer(content); writer.writerow(["Reference", "Loan ID", "Amount", "Principal", "Interest", "Payment Method", "Payment Date", "Status"])
        writer.writerows([[row.reference, row.loan_id, row.amount, row.principal_allocated, row.interest_allocated, row.payment_method, row.payment_date, row.status] for row in rows])
        return Response(content=content.getvalue(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=atbridge-collection-report.csv"})
    return {"report": report, "filters": {"start_date": start_date, "end_date": end_date}, "count": len(rows), "total": str(money(total)), "principal": str(money(principal)), "interest": str(money(interest)), "by_payment_method": {key: str(money(value)) for key, value in by_method.items()}}


@app.get("/api/v1/admin/repayments/settings")
def repayment_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.settings")
    item = db.scalar(select(RepaymentSetting).where(RepaymentSetting.key == "default"))
    return json.loads(item.value_json) if item else {"verification_required_for": ["bank_transfer", "pos", "agent_collection", "salary_deduction", "cheque", "online_payment"], "receipt_prefix": "RCT", "bulk_import_max_rows": 5000, "agent_remittance_grace_days": 1}


@app.put("/api/v1/admin/repayments/settings")
def update_repayment_settings(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "repayments", "admin")
    ensure_permission(db, user, "repayments.settings")
    if not isinstance(payload.get("verification_required_for", []), list) or int(payload.get("bulk_import_max_rows", 5000)) < 1: raise HTTPException(status_code=422, detail="Invalid repayment settings")
    item = db.scalar(select(RepaymentSetting).where(RepaymentSetting.key == "default"))
    if not item: item = RepaymentSetting(key="default"); db.add(item)
    item.value_json = json.dumps(payload); item.updated_by_id = user.id; audit(db, user.id, "repayment.settings.updated", "repayment_setting", str(item.id), "Repayment configuration changed"); db.commit()
    return payload


def _accounting_guard(db: Session, user: User, permission: str = "accounting.dashboard.view") -> None:
    ensure_permission(db, user, permission)


def _ledger_account_payload(db: Session, account: LedgerAccount) -> dict:
    debit = db.scalar(select(func.coalesce(func.sum(JournalLine.debit), 0)).where(JournalLine.account_id == account.id)) or Decimal("0")
    credit = db.scalar(select(func.coalesce(func.sum(JournalLine.credit), 0)).where(JournalLine.account_id == account.id)) or Decimal("0")
    return {"id": account.id, "code": account.code, "name": account.name, "account_type": account.account_type, "parent_id": account.parent_id, "description": account.description, "normal_balance": account.normal_balance, "branch": account.branch, "posting_allowed": account.posting_allowed, "active": account.active, "debit_total": str(money(debit)), "credit_total": str(money(credit)), "balance": str(money(debit - credit))}


def _journal_payload(db: Session, entry: JournalEntry) -> dict:
    lines = []
    for line in db.scalars(select(JournalLine).where(JournalLine.journal_entry_id == entry.id).order_by(JournalLine.id)):
        account = db.get(LedgerAccount, line.account_id)
        lines.append({"id": line.id, "account_id": line.account_id, "account_code": account.code if account else None, "account_name": account.name if account else None, "loan_id": line.loan_id, "debit": str(money(line.debit)), "credit": str(money(line.credit))})
    debit = sum((Decimal(item["debit"]) for item in lines), Decimal("0"))
    credit = sum((Decimal(item["credit"]) for item in lines), Decimal("0"))
    return {"id": entry.id, "reference": entry.reference, "description": entry.description, "source_type": entry.source_type, "source_id": entry.source_id, "status": entry.status, "posting_date": entry.posting_date or entry.created_at.date().isoformat(), "branch": entry.branch, "created_by_id": entry.created_by_id, "approved_by_id": entry.approved_by_id, "created_at": entry.created_at, "posted_at": entry.posted_at, "total_debit": str(money(debit)), "total_credit": str(money(credit)), "lines": lines}


@app.get("/api/v1/admin/accounting/summary")
def accounting_summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user)
    entries = list(db.scalars(select(JournalEntry)))
    debit = db.scalar(select(func.coalesce(func.sum(JournalLine.debit), 0))) or Decimal("0")
    credit = db.scalar(select(func.coalesce(func.sum(JournalLine.credit), 0))) or Decimal("0")
    unbalanced = 0
    for entry in entries:
        payload = _journal_payload(db, entry)
        if payload["total_debit"] != payload["total_credit"]: unbalanced += 1
    return {"total_posted_journals": sum(item.status == "posted" for item in entries), "pending_journal_reviews": sum(item.status in {"draft", "submitted", "pending_review"} for item in entries), "total_debit_entries": str(money(debit)), "total_credit_entries": str(money(credit)), "unbalanced_exceptions": unbalanced, "reconciliation_exceptions": int(db.scalar(select(func.count(BankStatementTransaction.id)).where(BankStatementTransaction.status.in_(("unmatched", "ambiguous", "exception")))) or 0), "open_periods": int(db.scalar(select(func.count(AccountingPeriod.id)).where(AccountingPeriod.status == "open")) or 0), "last_posting_date": max((item.posting_date or item.created_at.date().isoformat() for item in entries), default=None)}


@app.get("/api/v1/admin/accounting/readiness")
def accounting_readiness_report(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.reports.view")
    return accounting_readiness(db)


@app.get("/api/v1/admin/accounting/integrity")
def accounting_integrity_report(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.audit.view")
    return journal_integrity(db)


@app.get("/api/v1/admin/accounting/trial-balance")
def accounting_trial_balance_report(date_from: str | None = None, date_to: str | None = None, branch: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.reports.view")
    return trial_balance(db, date_from, date_to, branch)


@app.get("/api/v1/admin/accounting/accounts")
def accounting_accounts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.accounts.view")
    return [_ledger_account_payload(db, item) for item in db.scalars(select(LedgerAccount).order_by(LedgerAccount.code))]


@app.post("/api/v1/admin/accounting/accounts", status_code=201)
def create_accounting_account(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.accounts.manage")
    code = str(payload.get("code", "")).strip(); name = str(payload.get("name", "")).strip(); account_type = str(payload.get("account_type", "")).strip().lower()
    if not code or not name or account_type not in {"asset", "liability", "equity", "income", "expense"}: raise HTTPException(status_code=422, detail="Code, name and an approved account category are required")
    if db.scalar(select(LedgerAccount).where(LedgerAccount.code == code)): raise HTTPException(status_code=409, detail="Account code already exists")
    account = LedgerAccount(code=code, name=name, account_type=account_type, parent_id=payload.get("parent_id"), description=str(payload.get("description", "")), normal_balance=str(payload.get("normal_balance", "debit")), branch=payload.get("branch"), posting_allowed=bool(payload.get("posting_allowed", True)), active=True)
    db.add(account); audit(db, user.id, "accounting.account.created", "ledger_account", code, name); db.commit(); db.refresh(account)
    return _ledger_account_payload(db, account)


@app.patch("/api/v1/admin/accounting/accounts/{account_id}")
def update_accounting_account(account_id: int, payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.accounts.manage")
    account = db.get(LedgerAccount, account_id)
    if not account: raise HTTPException(status_code=404, detail="Ledger account not found")
    if "name" in payload: account.name = str(payload["name"]).strip()
    if "description" in payload: account.description = str(payload["description"])
    if "normal_balance" in payload and payload["normal_balance"] in {"debit", "credit"}: account.normal_balance = payload["normal_balance"]
    if "posting_allowed" in payload: account.posting_allowed = bool(payload["posting_allowed"])
    if "active" in payload:
        if not payload["active"] and db.scalar(select(JournalLine.id).where(JournalLine.account_id == account.id)): account.active = False
        else: account.active = bool(payload["active"])
    audit(db, user.id, "accounting.account.updated", "ledger_account", str(account.id), json.dumps(payload, default=str)); db.commit(); db.refresh(account)
    return _ledger_account_payload(db, account)


@app.get("/api/v1/admin/accounting/mappings")
def accounting_mappings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.mappings.manage")
    return [{"id": item.id, "event_key": item.event_key, "version": item.version, "debit_account_id": item.debit_account_id, "credit_account_id": item.credit_account_id, "status": item.status, "description": item.description, "approved_by_id": item.approved_by_id, "created_at": item.created_at} for item in db.scalars(select(AccountingMapping).order_by(AccountingMapping.event_key, AccountingMapping.version.desc()))]


@app.post("/api/v1/admin/accounting/mappings", status_code=201)
def create_accounting_mapping(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.mappings.manage")
    debit = db.get(LedgerAccount, payload.get("debit_account_id")); credit = db.get(LedgerAccount, payload.get("credit_account_id")); event_key = str(payload.get("event_key", "")).strip()
    if not event_key or not debit or not credit or debit.id == credit.id: raise HTTPException(status_code=422, detail="Event key and two different ledger accounts are required")
    if not debit.active or not credit.active or not debit.posting_allowed or not credit.posting_allowed: raise HTTPException(status_code=409, detail="Mappings require active posting-enabled accounts")
    version = int(db.scalar(select(func.coalesce(func.max(AccountingMapping.version), 0)).where(AccountingMapping.event_key == event_key)) or 0) + 1
    item = AccountingMapping(event_key=event_key, version=version, debit_account_id=debit.id, credit_account_id=credit.id, status="draft", description=str(payload.get("description", "")), created_by_id=user.id)
    db.add(item); audit(db, user.id, "accounting.mapping.created", "accounting_mapping", event_key, f"version={version}"); db.commit(); db.refresh(item)
    return {"id": item.id, "event_key": item.event_key, "version": item.version, "status": item.status, "debit_account_id": item.debit_account_id, "credit_account_id": item.credit_account_id}


@app.post("/api/v1/admin/accounting/mappings/{mapping_id}/activate")
def activate_accounting_mapping(mapping_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.mappings.manage")
    item = db.get(AccountingMapping, mapping_id)
    if not item: raise HTTPException(status_code=404, detail="Accounting mapping not found")
    debit = db.get(LedgerAccount, item.debit_account_id); credit = db.get(LedgerAccount, item.credit_account_id)
    if not debit or not credit or not debit.active or not credit.active: raise HTTPException(status_code=409, detail="Mapping accounts must remain active")
    db.query(AccountingMapping).filter(AccountingMapping.event_key == item.event_key, AccountingMapping.id != item.id, AccountingMapping.status == "active").update({AccountingMapping.status: "archived"}, synchronize_session=False)
    item.status = "active"; item.approved_by_id = user.id; audit(db, user.id, "accounting.mapping.activated", "accounting_mapping", str(item.id)); db.commit(); return {"id": item.id, "event_key": item.event_key, "version": item.version, "status": item.status}


@app.get("/api/v1/admin/accounting/periods")
def accounting_periods(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.periods.manage")
    return [{"id": item.id, "reference": item.reference, "year": item.year, "month": item.month, "starts_on": item.starts_on, "ends_on": item.ends_on, "status": item.status, "closed_at": item.closed_at, "closed_by_id": item.closed_by_id} for item in db.scalars(select(AccountingPeriod).order_by(AccountingPeriod.starts_on.desc()))]


@app.post("/api/v1/admin/accounting/periods", status_code=201)
def create_accounting_period(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.periods.manage")
    reference = str(payload.get("reference", "")).strip(); starts = str(payload.get("starts_on", "")); ends = str(payload.get("ends_on", ""))
    if not reference or len(starts) != 10 or len(ends) != 10: raise HTTPException(status_code=422, detail="Period reference and ISO dates are required")
    try: start_date = date.fromisoformat(starts); end_date = date.fromisoformat(ends)
    except ValueError: raise HTTPException(status_code=422, detail="Period dates must use YYYY-MM-DD")
    if end_date < start_date or db.scalar(select(AccountingPeriod).where(AccountingPeriod.reference == reference)): raise HTTPException(status_code=409, detail="Invalid or duplicate accounting period")
    item = AccountingPeriod(reference=reference, year=start_date.year, month=start_date.month, starts_on=starts, ends_on=ends, status="open"); db.add(item); audit(db, user.id, "accounting.period.created", "accounting_period", reference); db.commit(); db.refresh(item)
    return {"id": item.id, "reference": item.reference, "status": item.status, "starts_on": item.starts_on, "ends_on": item.ends_on}


@app.post("/api/v1/admin/accounting/periods/{period_id}/close")
def close_accounting_period(period_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.periods.close")
    item = db.get(AccountingPeriod, period_id)
    if not item: raise HTTPException(status_code=404, detail="Accounting period not found")
    if item.status != "open": raise HTTPException(status_code=409, detail="Accounting period is not open")
    exceptions = int(db.scalar(select(func.count(JournalEntry.id)).where(JournalEntry.status.in_(("draft", "submitted", "pending_review")), JournalEntry.posting_date >= item.starts_on, JournalEntry.posting_date <= item.ends_on)) or 0)
    if exceptions: raise HTTPException(status_code=409, detail=f"Resolve {exceptions} unposted journals before closing this period")
    item.status = "closed"; item.closed_at = datetime.now(timezone.utc); item.closed_by_id = user.id; audit(db, user.id, "accounting.period.closed", "accounting_period", str(item.id)); db.commit(); return {"id": item.id, "status": item.status}


@app.get("/api/v1/admin/accounting/journals")
def accounting_journals(status_filter: str = "", source_type: str = "", date_from: str | None = None, date_to: str | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.journals.view")
    query = select(JournalEntry).order_by(JournalEntry.created_at.desc())
    if status_filter: query = query.where(JournalEntry.status == status_filter)
    if source_type: query = query.where(JournalEntry.source_type == source_type)
    if date_from: query = query.where(JournalEntry.posting_date >= date_from)
    if date_to: query = query.where(JournalEntry.posting_date <= date_to)
    return [_journal_payload(db, item) for item in db.scalars(query.limit(250))]


@app.get("/api/v1/admin/accounting/journals/{journal_id}")
def accounting_journal_detail(journal_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.journals.view")
    item = db.get(JournalEntry, journal_id)
    if not item: raise HTTPException(status_code=404, detail="Journal not found")
    return _journal_payload(db, item)


@app.post("/api/v1/admin/accounting/journals", status_code=201)
def create_manual_journal(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.journals.create")
    raw_lines = payload.get("lines") or []
    if len(raw_lines) < 2: raise HTTPException(status_code=422, detail="A journal needs at least two lines")
    entry = JournalEntry(reference=f"JRN-{secrets.token_hex(6).upper()}", source_type="manual", source_id=f"manual-{secrets.token_hex(5).upper()}", description=str(payload.get("description", "")).strip(), status="draft", posting_date=payload.get("posting_date") or date.today().isoformat(), branch=payload.get("branch"), created_by_id=user.id)
    if not entry.description: raise HTTPException(status_code=422, detail="Journal description is required")
    db.add(entry); db.flush(); debit_total = Decimal("0"); credit_total = Decimal("0")
    for raw in raw_lines:
        account = db.get(LedgerAccount, raw.get("account_id")); debit = money(Decimal(str(raw.get("debit", "0")))); credit = money(Decimal(str(raw.get("credit", "0"))))
        if not account or not account.active or not account.posting_allowed or (debit > 0 and credit > 0) or debit < 0 or credit < 0: raise HTTPException(status_code=422, detail="Journal lines must use active posting accounts and one-sided non-negative amounts")
        if raw.get("loan_id"): raise HTTPException(status_code=422, detail="Manual journals cannot directly alter loan subledger balances")
        debit_total += debit; credit_total += credit; db.add(JournalLine(journal_entry_id=entry.id, account_id=account.id, debit=debit, credit=credit))
    if debit_total != credit_total or debit_total <= 0: raise HTTPException(status_code=422, detail="Journal debits and credits must balance")
    audit(db, user.id, "accounting.journal.created", "journal_entry", str(entry.id), entry.description); db.commit(); db.refresh(entry); return _journal_payload(db, entry)


@app.post("/api/v1/admin/accounting/journals/{journal_id}/post")
def post_manual_journal(journal_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.journals.post")
    entry = db.get(JournalEntry, journal_id)
    if not entry: raise HTTPException(status_code=404, detail="Journal not found")
    if entry.status != "draft": raise HTTPException(status_code=409, detail="Only draft journals can be posted")
    period = db.scalar(select(AccountingPeriod).where(AccountingPeriod.starts_on <= (entry.posting_date or date.today().isoformat()), AccountingPeriod.ends_on >= (entry.posting_date or date.today().isoformat())))
    if period and period.status != "open": raise HTTPException(status_code=409, detail="The accounting period is closed")
    if not period: raise HTTPException(status_code=409, detail="Create an open accounting period before posting a manual journal")
    entry.status = "posted"; entry.approved_by_id = user.id; entry.posted_at = datetime.now(timezone.utc); audit(db, user.id, "accounting.journal.posted", "journal_entry", str(entry.id)); db.commit(); return _journal_payload(db, entry)


def _statement_rows(content: bytes, filename: str) -> list[dict[str, str]]:
    if filename.lower().endswith(".csv"):
        return [dict(row) for row in csv.DictReader(io.StringIO(content.decode("utf-8-sig")))]
    if not filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=415, detail="Only CSV and XLSX bank statements are accepted")
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        shared: list[str] = []
        if "xl/sharedStrings.xml" in archive.namelist():
            root = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = ["".join(node.text or "" for node in item.iter() if node.tag.endswith("}t")) for item in root]
        root = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        rows: list[list[str]] = []
        for row in root.iter():
            if not row.tag.endswith("}row"): continue
            values: dict[int, str] = {}
            for cell in row:
                if not cell.tag.endswith("}c"): continue
                address = cell.attrib.get("r", "A1"); column = 0
                for char in re.match(r"[A-Z]+", address).group(0): column = column * 26 + ord(char) - 64
                column -= 1; value = next((node.text for node in cell if node.tag.endswith("}v")), "") or ""
                if cell.attrib.get("t") == "s" and value.isdigit() and int(value) < len(shared): value = shared[int(value)]
                values[column] = value
            if values: rows.append([values.get(index, "") for index in range(max(values) + 1)])
    if not rows: return []
    headers = [str(item).strip() for item in rows[0]]
    return [dict(zip(headers, row + [""] * (len(headers) - len(row)))) for row in rows[1:]]


def _statement_field(row: dict[str, str], names: tuple[str, ...]) -> str:
    normalized = {re.sub(r"[^a-z0-9]", "", str(key).lower()): str(value or "").strip() for key, value in row.items()}
    for name in names:
        if normalized.get(re.sub(r"[^a-z0-9]", "", name.lower())): return normalized[re.sub(r"[^a-z0-9]", "", name.lower())]
    return ""


def _statement_decimal(value: str) -> Decimal:
    normalized = str(value or "0").strip().replace(",", "")
    if normalized.startswith("(") and normalized.endswith(")"):
        normalized = f"-{normalized[1:-1]}"
    return Decimal(normalized or "0")


@app.get("/api/v1/admin/accounting/bank-accounts")
def accounting_bank_accounts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.bank_accounts.manage")
    return [{"id": item.id, "reference": item.reference, "name": item.name, "bank_name": item.bank_name, "masked_account_number": item.masked_account_number, "account_type": item.account_type, "branch": item.branch, "ledger_account_id": item.ledger_account_id, "active": item.active} for item in db.scalars(select(BankAccount).order_by(BankAccount.name))]


@app.post("/api/v1/admin/accounting/bank-accounts", status_code=201)
def create_accounting_bank_account(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.bank_accounts.manage")
    ledger = db.get(LedgerAccount, payload.get("ledger_account_id"))
    if not ledger or not ledger.active or not ledger.posting_allowed: raise HTTPException(status_code=422, detail="Select an active posting-enabled ledger account")
    reference = str(payload.get("reference", "")).strip() or f"BANK-{secrets.token_hex(4).upper()}"
    item = BankAccount(reference=reference, name=str(payload.get("name", "")).strip(), bank_name=str(payload.get("bank_name", "")).strip(), masked_account_number=str(payload.get("masked_account_number", "")).strip(), account_type=str(payload.get("account_type", "bank")), branch=payload.get("branch"), ledger_account_id=ledger.id, created_by_id=user.id)
    if not item.name or not item.bank_name or not item.masked_account_number: raise HTTPException(status_code=422, detail="Bank account name, bank name and masked account number are required")
    db.add(item); audit(db, user.id, "accounting.bank_account.created", "bank_account", reference); db.commit(); db.refresh(item)
    return {"id": item.id, "reference": item.reference, "name": item.name, "bank_name": item.bank_name, "masked_account_number": item.masked_account_number, "active": item.active}


@app.post("/api/v1/admin/accounting/bank-statements/import", status_code=201)
def import_bank_statement(bank_account_id: int = Form(...), mapping_json: str = Form("{}"), file: UploadFile = File(...), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.statements.import")
    bank = db.get(BankAccount, bank_account_id)
    if not bank or not bank.active: raise HTTPException(status_code=404, detail="Active bank account not found")
    content = file.file.read()
    rows = _statement_rows(content, file.filename or "statement.csv")
    try: mapping = json.loads(mapping_json or "{}")
    except json.JSONDecodeError: raise HTTPException(status_code=422, detail="Column mapping must be valid JSON")
    item = BankStatementImport(reference=f"BSI-{secrets.token_hex(6).upper()}", bank_account_id=bank.id, filename=Path(file.filename or "statement").name, uploaded_by_id=user.id, status="validated")
    db.add(item); db.flush(); valid = duplicates = invalid = 0
    aliases = {"transaction_date": (mapping.get("transaction_date", "transaction_date"), "date", "transaction date"), "value_date": (mapping.get("value_date", "value_date"), "value date"), "reference": (mapping.get("reference", "reference"), "transaction reference", "transaction_ref", "ref"), "description": (mapping.get("description", "description"), "narration", "details"), "debit": (mapping.get("debit", "debit"), "debit amount"), "credit": (mapping.get("credit", "credit"), "credit amount"), "amount": (mapping.get("amount", "amount"), "transaction amount"), "balance": (mapping.get("balance", "balance"), "running balance")}
    for raw in rows:
        transaction_date = _statement_field(raw, aliases["transaction_date"]); reference = _statement_field(raw, aliases["reference"]); description = _statement_field(raw, aliases["description"])
        if len(transaction_date) != 10 or not (reference or description): invalid += 1; continue
        try:
            debit = money(_statement_decimal(_statement_field(raw, aliases["debit"]))); credit = money(_statement_decimal(_statement_field(raw, aliases["credit"]))); amount = money(_statement_decimal(_statement_field(raw, aliases["amount"]))); balance_text = _statement_field(raw, aliases["balance"]); running = money(_statement_decimal(balance_text)) if balance_text else None
        except Exception: invalid += 1; continue
        if not amount: amount = credit - debit
        fingerprint = hashlib.sha256("|".join((transaction_date, reference, description, str(debit), str(credit), str(amount))).encode()).hexdigest()
        duplicate = db.scalar(select(BankStatementTransaction).where(BankStatementTransaction.fingerprint == fingerprint))
        tx = BankStatementTransaction(import_id=item.id, transaction_date=transaction_date, value_date=_statement_field(raw, aliases["value_date"]) or None, transaction_reference=reference or None, description=description, debit_amount=debit, credit_amount=credit, amount=amount, running_balance=running, fingerprint=fingerprint, status="duplicate" if duplicate else "unmatched", duplicate_of_id=duplicate.id if duplicate else None)
        db.add(tx); duplicates += 1 if duplicate else 0; valid += 1
    item.total_records = len(rows); item.valid_records = valid; item.duplicate_records = duplicates; item.invalid_records = invalid; item.status = "imported" if valid else "invalid"
    audit(db, user.id, "accounting.bank_statement.imported", "bank_statement_import", item.reference, f"valid={valid};duplicates={duplicates};invalid={invalid}"); db.commit(); db.refresh(item)
    return {"id": item.id, "reference": item.reference, "status": item.status, "total_records": item.total_records, "valid_records": valid, "duplicate_records": duplicates, "invalid_records": invalid}


@app.get("/api/v1/admin/accounting/reconciliation")
def accounting_reconciliation(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.reconciliation.view")
    transactions = list(db.scalars(select(BankStatementTransaction).order_by(BankStatementTransaction.created_at.desc()).limit(250)))
    rows = []
    for tx in transactions:
        transaction_text = " ".join(filter(None, (tx.transaction_reference or "", tx.description or ""))).lower()
        candidates = []
        repayment_rows = db.execute(select(Repayment, Loan, User, CustomerProfile).join(Loan, Loan.id == Repayment.loan_id).join(User, User.id == Loan.customer_id).outerjoin(CustomerProfile, CustomerProfile.user_id == User.id).where(Repayment.status.in_(("confirmed", "posted"))).order_by(Repayment.received_at.desc()).limit(1000)).all()
        for repayment, loan, customer, profile in repayment_rows:
            score = 0; reasons: list[str] = []
            reference_exact = bool(tx.transaction_reference and tx.transaction_reference.lower() in {repayment.reference.lower(), (repayment.transaction_reference or "").lower()})
            if reference_exact: score += 100; reasons.append("Exact repayment reference found")
            for value, reason, points in ((loan.reference, "Loan reference found in bank narrative", 45), (profile.customer_reference if profile else None, "Customer reference found in bank narrative", 40), (repayment.narration, "Repayment narration aligns with bank description", 20)):
                if value and str(value).lower() in transaction_text: score += points; reasons.append(reason)
            if money(abs(repayment.amount)) == money(abs(tx.amount)): score += 30; reasons.append("Amount matches")
            payment_dates = {repayment.payment_date, repayment.received_at.date().isoformat() if repayment.received_at else None}
            if payment_dates.intersection({tx.transaction_date, tx.value_date}): score += 15; reasons.append("Transaction or value date matches")
            if score: candidates.append((score, repayment, loan, customer, profile, reasons, reference_exact))
        candidates.sort(key=lambda item: (-item[0], -(item[1].received_at.timestamp() if item[1].received_at else 0)))
        top = candidates[:10]
        exact_count = sum(item[6] for item in top)
        remittance_refs = []
        if tx.transaction_reference:
            remittance_refs = [{"type": "agent_remittance", "reference": item.reference} for item in db.scalars(select(AgentRemittance).where(or_(AgentRemittance.reference == tx.transaction_reference, AgentRemittance.transaction_reference == tx.transaction_reference)).limit(5))]
            remittance_refs += [{"type": "employer_remittance", "reference": item.reference} for item in db.scalars(select(EmployerRemittance).where(or_(EmployerRemittance.reference == tx.transaction_reference, EmployerRemittance.transaction_reference == tx.transaction_reference)).limit(5))]
        if top and exact_count == 1: confidence = "exact"
        elif len(top) == 1 and top[0][0] >= 70: confidence = "high"
        elif len(top) > 1 and top[0][0] == top[1][0]: confidence = "multiple_candidates"
        elif top: confidence = "possible"
        else: confidence = "unmatched"
        rows.append({"id": tx.id, "date": tx.transaction_date, "value_date": tx.value_date, "reference": tx.transaction_reference, "description": tx.description, "amount": str(money(tx.amount)), "status": tx.status, "reference_matches": remittance_refs, "candidates": [{"id": repayment.id, "reference": repayment.reference, "amount": str(money(repayment.amount)), "payment_date": repayment.payment_date, "exact_reference": exact, "loan_reference": loan.reference, "customer_reference": profile.customer_reference if profile else None, "customer_name": customer.full_name, "confidence": "exact" if exact else ("high" if score >= 70 else "possible"), "match_score": score, "reasons": reasons} for score, repayment, loan, customer, profile, reasons, exact in top], "confidence": confidence})
    return {"total_imported": len(transactions), "matched": sum(item.status == "matched" for item in transactions), "suggested": sum(item.status == "unmatched" and row["confidence"] in {"exact", "high", "possible"} for item, row in zip(transactions, rows)), "unmatched": sum(item.status == "unmatched" for item in transactions), "duplicates": sum(item.status == "duplicate" for item in transactions), "transactions": rows}


@app.post("/api/v1/admin/accounting/reconciliation/{transaction_id}/review")
def review_bank_reconciliation(transaction_id: int, payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.reconciliation.match")
    tx = db.get(BankStatementTransaction, transaction_id)
    if not tx: raise HTTPException(status_code=404, detail="Bank transaction not found")
    action = str(payload.get("action", "")).lower(); source_type = str(payload.get("source_type", "repayment")); source_id = str(payload.get("source_id", ""))
    if action not in {"match", "reject"}: raise HTTPException(status_code=422, detail="Action must be match or reject")
    if action == "match":
        if source_type != "repayment": raise HTTPException(status_code=422, detail="Only an existing repayment can be matched")
        try: repayment = db.get(Repayment, int(source_id))
        except ValueError: repayment = None
        if not repayment: raise HTTPException(status_code=404, detail="Only an existing repayment can be matched")
        if money(abs(repayment.amount)) != money(abs(tx.amount)): raise HTTPException(status_code=409, detail="Partial allocation is not supported by this review action; use the authorised repayment workflow")
        if db.scalar(select(ReconciliationMatch.id).where(ReconciliationMatch.bank_transaction_id == tx.id, ReconciliationMatch.status == "approved")): raise HTTPException(status_code=409, detail="Bank transaction is already matched")
        db.add(ReconciliationMatch(bank_transaction_id=tx.id, source_type=source_type, source_id=source_id, match_type="manual_review", confidence="reviewed", allocated_amount=tx.amount, status="approved", reviewed_by_id=user.id, reviewed_at=datetime.now(timezone.utc), notes=str(payload.get("notes", ""))))
        tx.status = "matched"
    else: tx.status = "exception"
    audit(db, user.id, "accounting.reconciliation.reviewed", "bank_statement_transaction", str(tx.id), f"action={action};source={source_type}:{source_id}"); db.commit(); return {"id": tx.id, "status": tx.status}


def _settlement_policy_payload(item: SettlementPolicy) -> dict:
    return {"id": item.id, "product_id": item.product_id, "version": item.version, "status": item.status, "eligibility": item.eligibility, "calculation_method": item.calculation_method, "future_interest_treatment": item.future_interest_treatment, "rebate_percent": str(item.rebate_percent), "settlement_charge": str(item.settlement_charge), "waiver_approval_required": item.waiver_approval_required, "quotation_validity_days": item.quotation_validity_days, "approval_required": item.approval_required, "rules": json.loads(item.rules_json or "{}"), "approved_by_id": item.approved_by_id, "created_at": item.created_at}


@app.get("/api/v1/admin/settled-loans/policies")
def settlement_policies(product_id: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.view", "settled_loans.policy.manage", any_permission=True)
    query = select(SettlementPolicy).order_by(SettlementPolicy.product_id, SettlementPolicy.version.desc())
    if product_id: query = query.where(SettlementPolicy.product_id == product_id)
    return [_settlement_policy_payload(item) for item in db.scalars(query)]


@app.post("/api/v1/admin/settled-loans/policies", status_code=201)
def create_settlement_policy(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; ensure_module_enabled(db, user, "settled-loans", "admin"); ensure_permission(db, user, "settled_loans.policy.manage")
    product = db.get(LoanProduct, payload.get("product_id"))
    if not product: raise HTTPException(status_code=404, detail="Loan product not found")
    version = int(db.scalar(select(func.coalesce(func.max(SettlementPolicy.version), 0)).where(SettlementPolicy.product_id == product.id)) or 0) + 1
    method = str(payload.get("calculation_method", "contractual_balance")); future_treatment = str(payload.get("future_interest_treatment", "not_configured"))
    if method not in {"contractual_balance", "configured_rebate"} or future_treatment not in {"not_configured", "contractual_interest_only", "rebate_future_interest"}: raise HTTPException(status_code=422, detail="Unsupported settlement policy method")
    policy = SettlementPolicy(product_id=product.id, version=version, status="draft", eligibility=str(payload.get("eligibility", "eligible_when_current")), calculation_method=method, future_interest_treatment=future_treatment, rebate_percent=money(Decimal(str(payload.get("rebate_percent", "0")))), settlement_charge=money(Decimal(str(payload.get("settlement_charge", "0")))), waiver_approval_required=bool(payload.get("waiver_approval_required", True)), quotation_validity_days=int(payload.get("quotation_validity_days", 0)), approval_required=bool(payload.get("approval_required", True)), rules_json=json.dumps(payload.get("rules", {})), created_by_id=user.id)
    if policy.rebate_percent < 0 or policy.rebate_percent > 100 or policy.settlement_charge < 0 or policy.quotation_validity_days < 0: raise HTTPException(status_code=422, detail="Settlement policy values are invalid")
    db.add(policy); audit(db, user.id, "settlement.policy.created", "settlement_policy", str(product.id), f"version={version}"); db.commit(); db.refresh(policy); return _settlement_policy_payload(policy)


@app.post("/api/v1/admin/settled-loans/policies/{policy_id}/activate")
def activate_settlement_policy(policy_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; ensure_module_enabled(db, user, "settled-loans", "admin"); ensure_permission(db, user, "settled_loans.policy.manage")
    policy = db.get(SettlementPolicy, policy_id)
    if not policy: raise HTTPException(status_code=404, detail="Settlement policy not found")
    if policy.calculation_method != "contractual_balance" and policy.future_interest_treatment == "not_configured": raise HTTPException(status_code=409, detail="Complete the policy calculation configuration before activation")
    db.query(SettlementPolicy).filter(SettlementPolicy.product_id == policy.product_id, SettlementPolicy.id != policy.id, SettlementPolicy.status == "active").update({SettlementPolicy.status: "archived"}, synchronize_session=False)
    policy.status = "active"; policy.approved_by_id = user.id; policy.approved_at = datetime.now(timezone.utc); audit(db, user.id, "settlement.policy.activated", "settlement_policy", str(policy.id)); db.commit(); return _settlement_policy_payload(policy)


def _quotation_payload(db: Session, item: SettlementQuotation) -> dict:
    request = db.get(SettlementRequest, item.settlement_request_id); customer = db.get(User, item.customer_id); snapshot = json.loads(item.snapshot_json or "{}")
    return {"id": item.id, "reference": item.reference, "settlement_request_id": item.settlement_request_id, "loan_id": item.loan_id, "customer_id": item.customer_id, "customer_name": f"{customer.first_name} {customer.last_name}".strip() if customer else "Customer", "request_reference": request.reference if request else None, "status": item.status, "proposed_settlement_date": item.proposed_settlement_date, "expires_at": item.expires_at, "amount": str(money(item.amount)), "snapshot": snapshot, "created_at": item.created_at}


@app.post("/api/v1/admin/settled-loans/requests/{request_id}/quotation", status_code=201)
def create_settlement_quotation(request_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; ensure_module_enabled(db, user, "settled-loans", "admin"); ensure_permission(db, user, "settled_loans.requests.review")
    request = db.get(SettlementRequest, request_id); loan = db.get(Loan, request.loan_id) if request else None
    if not request or not loan: raise HTTPException(status_code=404, detail="Settlement request not found")
    policy = db.scalar(select(SettlementPolicy).where(SettlementPolicy.product_id == loan.product_id, SettlementPolicy.status == "active").order_by(SettlementPolicy.version.desc()))
    if not policy: raise HTTPException(status_code=409, detail="Settlement policy is not configured for this loan product")
    if policy.calculation_method != "contractual_balance": raise HTTPException(status_code=409, detail="This settlement calculation method is not supported by the current financial engine")
    components = _settlement_components(db, loan); base = components["balance"]
    rebate = money(base * policy.rebate_percent / Decimal("100")); amount = money(max(Decimal("0"), base - rebate + policy.settlement_charge))
    expires = (date.fromisoformat(request.proposed_settlement_date) + timedelta(days=policy.quotation_validity_days)).isoformat() if policy.quotation_validity_days else None
    snapshot = {"basis": "verified authoritative loan balances", "policy_id": policy.id, "policy_version": policy.version, "original_principal": str(loan.principal), "principal": str(loan.principal_outstanding), "interest": str(loan.interest_outstanding), "fees": str(components["fees_repaid"]), "penalties": str(components["penalties_repaid"]), "rebate": str(rebate), "settlement_charge": str(policy.settlement_charge), "total": str(amount), "generated_on": date.today().isoformat()}
    item = SettlementQuotation(reference=f"SQT-{secrets.token_hex(6).upper()}", settlement_request_id=request.id, loan_id=loan.id, customer_id=loan.customer_id, status="pending_approval" if policy.approval_required else "issued", proposed_settlement_date=request.proposed_settlement_date, expires_at=expires, amount=amount, snapshot_json=json.dumps(snapshot), approved_by_id=user.id if not policy.approval_required else None, created_by_id=user.id)
    db.add(item); request.status = "quoted"; audit(db, user.id, "settlement.quotation.created", "settlement_quotation", item.reference, f"policy_version={policy.version}"); db.commit(); db.refresh(item); return _quotation_payload(db, item)


@app.get("/api/v1/admin/settled-loans/quotations")
def list_settlement_quotations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.view", "settled_loans.requests.review", any_permission=True)
    return [_quotation_payload(db, item) for item in db.scalars(select(SettlementQuotation).order_by(SettlementQuotation.created_at.desc()))]


@app.post("/api/v1/admin/settled-loans/quotations/{quotation_id}/approve")
def approve_settlement_quotation(quotation_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; ensure_module_enabled(db, user, "settled-loans", "admin"); ensure_permission(db, user, "settled_loans.requests.review")
    item = db.get(SettlementQuotation, quotation_id)
    if not item: raise HTTPException(status_code=404, detail="Settlement quotation not found")
    if item.status != "pending_approval": raise HTTPException(status_code=409, detail="Quotation is not awaiting approval")
    item.status = "issued"; item.approved_by_id = user.id; audit(db, user.id, "settlement.quotation.approved", "settlement_quotation", str(item.id)); db.commit(); return _quotation_payload(db, item)


@app.get("/api/v1/admin/settled-loans/quotations/{quotation_id}/pdf")
def settlement_quotation_pdf(quotation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.view")
    item = db.get(SettlementQuotation, quotation_id)
    if not item: raise HTTPException(status_code=404, detail="Settlement quotation not found")
    payload = _quotation_payload(db, item); snapshot = payload["snapshot"]
    import pymupdf as fitz
    document = fitz.open(); page = document.new_page(width=595, height=842)
    lines = ["ATBRIDGE LOAN", "SETTLEMENT QUOTATION", "", f"Quotation reference: {item.reference}", f"Customer: {payload['customer_name']}", f"Loan reference: {db.get(Loan, item.loan_id).reference}", f"Calculation date: {snapshot.get('generated_on')}", f"Proposed settlement date: {item.proposed_settlement_date}", f"Quotation expiry: {item.expires_at or 'Not configured'}", f"Outstanding principal: NGN {Decimal(snapshot.get('principal', '0')):,.2f}", f"Applicable interest: NGN {Decimal(snapshot.get('interest', '0')):,.2f}", f"Fees and penalties: NGN {(Decimal(snapshot.get('fees', '0')) + Decimal(snapshot.get('penalties', '0'))):,.2f}", f"Approved rebate: NGN {Decimal(snapshot.get('rebate', '0')):,.2f}", f"Settlement charge: NGN {Decimal(snapshot.get('settlement_charge', '0')):,.2f}", f"Total required settlement: NGN {Decimal(snapshot.get('total', '0')):,.2f}", "", "This quotation does not settle the loan. Settlement occurs only after verified payment and financial validation."]
    page.insert_textbox((55, 55, 540, 780), "\n".join(lines), fontsize=11, fontname="helv", lineheight=1.35)
    return Response(content=document.tobytes(), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=Atbridge-Quotation-{item.reference}.pdf"})


@app.get("/api/v1/admin/refunds")
def admin_refunds(user: User = Depends(current_user), db: Session = Depends(get_db)):
    _accounting_guard(db, user, "accounting.reconciliation.view")
    return [{"id": item.id, "reference": item.reference, "customer_id": item.customer_id, "loan_id": item.loan_id, "repayment_id": item.repayment_id, "amount": str(money(item.amount)), "status": item.status, "reason": item.reason, "payment_reference": item.payment_reference, "paid_at": item.paid_at, "created_at": item.created_at} for item in db.scalars(select(RefundRequest).order_by(RefundRequest.created_at.desc()))]


@app.post("/api/v1/admin/refunds", status_code=201)
def create_refund_request(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.reconciliation.correct")
    credit = db.get(UnappliedCredit, payload.get("unapplied_credit_id")) if payload.get("unapplied_credit_id") else None
    amount = money(Decimal(str(payload.get("amount", credit.amount if credit else "0"))))
    if amount <= 0: raise HTTPException(status_code=422, detail="Refund amount must be positive")
    if credit and amount > money(credit.amount - credit.amount_applied): raise HTTPException(status_code=409, detail="Refund exceeds available customer credit")
    repayment = db.get(Repayment, credit.repayment_id) if credit else db.get(Repayment, payload.get("repayment_id"))
    repayment_loan = db.get(Loan, repayment.loan_id) if repayment else None
    customer_id = payload.get("customer_id") or (repayment_loan.customer_id if repayment_loan else None)
    loan_id = repayment.loan_id if repayment else payload.get("loan_id")
    if not customer_id: raise HTTPException(status_code=422, detail="Customer or unapplied credit is required")
    item = RefundRequest(reference=f"RFD-{secrets.token_hex(6).upper()}", customer_id=customer_id, loan_id=loan_id, repayment_id=repayment.id if repayment else None, amount=amount, status="refund_requested", reason=str(payload.get("reason", "")), requested_by_id=user.id)
    db.add(item); audit(db, user.id, "refund.requested", "refund_request", item.reference, item.reason); db.commit(); db.refresh(item); return {"id": item.id, "reference": item.reference, "amount": str(item.amount), "status": item.status}


@app.post("/api/v1/admin/refunds/{refund_id}/review")
def review_refund_request(refund_id: int, payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; _accounting_guard(db, user, "accounting.reconciliation.correct")
    item = db.get(RefundRequest, refund_id)
    if not item: raise HTTPException(status_code=404, detail="Refund request not found")
    action = str(payload.get("action", "")).lower()
    if action == "approve": item.status = "approved"; item.approved_by_id = user.id
    elif action == "reject": item.status = "rejected"
    elif action == "paid":
        if item.status != "approved" or not str(payload.get("payment_reference", "")).strip(): raise HTTPException(status_code=409, detail="An approved refund and actual payment reference are required")
        item.status = "refunded"; item.payment_reference = str(payload["payment_reference"]).strip(); item.paid_at = datetime.now(timezone.utc)
    else: raise HTTPException(status_code=422, detail="Action must be approve, reject or paid")
    audit(db, user.id, f"refund.{item.status}", "refund_request", str(item.id), str(payload.get("reason", ""))); db.commit(); return {"id": item.id, "reference": item.reference, "status": item.status, "payment_reference": item.payment_reference}


@app.get("/api/v1/admin/collateral-releases")
def collateral_releases(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_permission(db, user, "settled_loans.view", "loan_recovery.view", any_permission=True)
    return [{"id": item.id, "reference": item.reference, "loan_id": item.loan_id, "customer_id": item.customer_id, "status": item.status, "reason": item.reason, "supporting_documents": json.loads(item.supporting_documents_json or "[]"), "created_at": item.created_at, "reviewed_at": item.reviewed_at} for item in db.scalars(select(CollateralReleaseRequest).order_by(CollateralReleaseRequest.created_at.desc()))]


@app.post("/api/v1/admin/collateral-releases", status_code=201)
def create_collateral_release(payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; ensure_permission(db, user, "settled_loans.finalize")
    loan = db.get(Loan, payload.get("loan_id"))
    if not loan or loan.status != "settled": raise HTTPException(status_code=409, detail="Collateral release requires a settled loan")
    existing = db.scalar(select(CollateralReleaseRequest).where(CollateralReleaseRequest.loan_id == loan.id, CollateralReleaseRequest.status.in_(("pending_release", "approved_for_release"))))
    if existing: return {"id": existing.id, "reference": existing.reference, "status": existing.status}
    item = CollateralReleaseRequest(reference=f"CRL-{secrets.token_hex(6).upper()}", loan_id=loan.id, customer_id=loan.customer_id, status="pending_release", reason=str(payload.get("reason", "")), supporting_documents_json=json.dumps(payload.get("supporting_documents", [])), requested_by_id=user.id)
    db.add(item); audit(db, user.id, "collateral.release.requested", "collateral_release_request", item.reference, item.reason); db.commit(); db.refresh(item); return {"id": item.id, "reference": item.reference, "status": item.status}


@app.post("/api/v1/admin/collateral-releases/{release_id}/review")
def review_collateral_release(release_id: int, payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth; ensure_permission(db, user, "settled_loans.finalize")
    item = db.get(CollateralReleaseRequest, release_id)
    if not item: raise HTTPException(status_code=404, detail="Collateral release request not found")
    action = str(payload.get("action", "")).lower(); transitions = {"approve": "approved_for_release", "reject": "release_exception", "release": "released"}
    if action not in transitions: raise HTTPException(status_code=422, detail="Action must be approve, reject or release")
    if action == "release" and item.status != "approved_for_release": raise HTTPException(status_code=409, detail="Release must be approved before confirmation")
    item.status = transitions[action]; item.reviewed_by_id = user.id; item.reviewed_at = datetime.now(timezone.utc); audit(db, user.id, f"collateral.release.{item.status}", "collateral_release_request", str(item.id), str(payload.get("reason", ""))); db.commit(); return {"id": item.id, "reference": item.reference, "status": item.status}


def _settlement_payload(db: Session, settlement: LoanSettlement) -> dict:
    loan = db.get(Loan, settlement.loan_id)
    customer = db.get(User, settlement.customer_id)
    profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == settlement.customer_id))
    product = db.get(LoanProduct, loan.product_id) if loan else None
    return {"id": settlement.id, "reference": settlement.reference, "loan_id": settlement.loan_id, "loan_reference": loan.reference if loan else None, "customer_id": settlement.customer_id, "customer_name": f"{customer.first_name} {customer.last_name}".strip() if customer else "Customer", "customer_reference": profile.customer_reference if profile else None, "phone": customer.phone if customer else None, "product_id": product.id if product else None, "product_name": product.name if product else "Loan", "branch": profile.branch if profile else None, "original_principal": str(money(settlement.original_principal)), "principal_repaid": str(money(settlement.principal_repaid)), "interest_repaid": str(money(settlement.interest_repaid)), "fees_repaid": str(money(settlement.fees_repaid)), "penalties_repaid": str(money(settlement.penalties_repaid)), "total_repaid": str(money(settlement.total_repaid)), "excess_payment": str(money(settlement.excess_payment)), "outstanding_balance": str(money(settlement.outstanding_balance)), "settlement_type": settlement.settlement_type, "status": settlement.status, "settlement_date": settlement.settlement_date, "statement_status": settlement.statement_status, "clearance_status": settlement.clearance_status, "validation": json.loads(settlement.validation_json or "[]"), "calculation": json.loads(settlement.calculation_json or "{}"), "created_at": settlement.created_at.isoformat()}


def _try_generate_clearance_document(db: Session, settlement: LoanSettlement, loan: Loan, actor_id: int | None) -> None:
    product_id = loan.product_id
    candidates = list(db.scalars(select(OfferLetterTemplate).where(OfferLetterTemplate.status == "published", OfferLetterTemplate.document_type == "clearance_letter").order_by(OfferLetterTemplate.name)))
    selected: tuple[OfferLetterTemplate, OfferLetterTemplateVersion] | None = None
    for template in candidates:
        assignment = db.scalar(select(OfferLetterTemplateProduct).where(OfferLetterTemplateProduct.template_id == template.id, OfferLetterTemplateProduct.product_id == product_id))
        if not assignment and template.assigned_product_id != product_id: continue
        version = db.scalar(select(OfferLetterTemplateVersion).where(OfferLetterTemplateVersion.template_id == template.id, OfferLetterTemplateVersion.status == "published").order_by(OfferLetterTemplateVersion.version.desc()))
        if version:
            if selected and assignment and assignment.is_default: raise HTTPException(status_code=409, detail="More than one default clearance-letter template is assigned to this product")
            if not selected or (assignment and assignment.is_default): selected = (template, version)
    if not selected:
        settlement.clearance_status = "not_configured"
        return
    existing = db.scalar(select(SettlementDocument).where(SettlementDocument.settlement_id == settlement.id, SettlementDocument.document_type == "clearance_letter"))
    if existing and existing.storage_name: settlement.clearance_status = "available"; return
    template, version = selected; customer = db.get(User, settlement.customer_id); profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == settlement.customer_id)); product = db.get(LoanProduct, loan.product_id)
    values = {"customer_full_name": f"{customer.first_name} {customer.last_name}".strip() if customer else "Customer", "customer_reference": profile.customer_reference if profile else "", "customer_address": profile.address if profile else "", "loan_reference": loan.reference, "loan_product_name": product.name if product else "Loan", "original_loan_amount": str(money(settlement.original_principal)), "disbursement_date": loan.disbursed_at, "maturity_date": max((item.due_date for item in loan.installments), default=""), "settlement_date": settlement.settlement_date, "settlement_reference": settlement.reference, "total_principal_repaid": str(money(settlement.principal_repaid)), "total_interest_paid": str(money(settlement.interest_repaid)), "total_amount_repaid": str(money(settlement.total_repaid)), "outstanding_balance": str(money(settlement.outstanding_balance)), "settlement_type": settlement.settlement_type, "company_name": settings.app_name, "company_address": "", "authorised_signatory": "", "document_reference": settlement.reference}
    content = re.sub(r"\{\{\s*([a-z_]+)\s*\}\}", lambda match: str(values.get(match.group(1), match.group(0))), version.content_html)
    document_bytes = render_offer_template_preview(content, settings, template.name); storage_dir = Path(settings.document_storage_path).resolve() / "settlements"; storage_dir.mkdir(parents=True, exist_ok=True); storage_name = f"settlements/{secrets.token_hex(16)}.pdf"; (Path(settings.document_storage_path).resolve() / storage_name).write_bytes(document_bytes)
    if not existing: existing = SettlementDocument(settlement_id=settlement.id, reference=f"CLR-{secrets.token_hex(6).upper()}", document_type="clearance_letter", snapshot_json=json.dumps(values), generated_by_id=actor_id); db.add(existing)
    existing.status = "issued"; existing.storage_name = storage_name; existing.template_id = template.id; existing.template_version = version.version; existing.sha256 = hashlib.sha256(document_bytes).hexdigest(); existing.mime_type = "application/pdf"; settlement.clearance_status = "available"
    audit(db, actor_id, "settlement.clearance_letter.generated", "settlement_document", existing.reference, f"template={template.id};version={version.version}")


def _settlement_scope_allowed(db: Session, user: User, customer_id: int) -> bool:
    if user.role in {"super_admin", "administrator", "management"}:
        return True
    branch = _kyc_staff_branch(db, user)
    customer = db.get(User, customer_id)
    return not branch or bool(customer and customer.profile and customer.profile.branch == branch)


def _settlement_summary(db: Session, settlements: list[LoanSettlement]) -> dict:
    today = date.today().isoformat()
    month = today[:7]
    settled = [item for item in settlements if item.status in {"settled", "completed"}]
    return {"total_settled_loans": len(settled), "settled_today": sum(item.settlement_date == today for item in settled), "settled_this_month": sum(item.settlement_date.startswith(month) for item in settled), "total_principal_recovered": str(money(sum((item.principal_repaid for item in settled), Decimal("0")))), "total_interest_recovered": str(money(sum((item.interest_repaid for item in settled), Decimal("0")))), "total_fees_recovered": str(money(sum((item.fees_repaid + item.penalties_repaid for item in settled), Decimal("0")))), "normal_settlements": sum(item.settlement_type == "normal" for item in settled), "early_settlements": sum(item.settlement_type == "early" for item in settled), "recovery_settlements": sum(item.settlement_type == "recovery" for item in settled), "pending_closure": sum(item.status == "pending_closure" for item in settlements)}


@app.get("/api/v1/admin/settled-loans/summary", response_model=SettlementSummaryOut)
def admin_settled_loan_summary(user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.view")
    settlements = [item for item in db.scalars(select(LoanSettlement).order_by(LoanSettlement.settlement_date.desc(), LoanSettlement.id.desc())) if _settlement_scope_allowed(db, user, item.customer_id)]
    return _settlement_summary(db, settlements)


@app.get("/api/v1/admin/settled-loans")
def admin_settled_loans(q: str = "", settlement_type: str = "", status_filter: str = "", branch: str = "", product_id: int | None = None, date_from: str | None = None, date_to: str | None = None, skip: int = 0, limit: int = 50, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.view")
    settlements = [item for item in db.scalars(select(LoanSettlement).order_by(LoanSettlement.settlement_date.desc(), LoanSettlement.id.desc())) if _settlement_scope_allowed(db, user, item.customer_id)]
    rows = []
    query = q.strip().lower()
    for item in settlements:
        payload = _settlement_payload(db, item)
        haystack = " ".join(str(payload.get(key) or "") for key in ("reference", "customer_name", "customer_reference", "loan_reference", "phone", "product_name")).lower()
        if query and query not in haystack: continue
        if settlement_type and item.settlement_type != settlement_type: continue
        if status_filter and item.status != status_filter: continue
        if branch and payload["branch"] != branch: continue
        if product_id and payload["product_id"] != product_id: continue
        if date_from and item.settlement_date < date_from: continue
        if date_to and item.settlement_date > date_to: continue
        rows.append(payload)
    return {"items": rows[max(0, skip):max(0, skip) + min(limit, 100)], "total": len(rows), "summary": _settlement_summary(db, settlements)}


@app.get("/api/v1/admin/settled-loans/requests")
def admin_settlement_requests(status_filter: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.view", "settled_loans.requests.review", any_permission=True)
    requests = list(db.scalars(select(SettlementRequest).order_by(SettlementRequest.created_at.desc())))
    output = []
    for item in requests:
        if status_filter and item.status != status_filter: continue
        payload = SettlementRequestOut(id=item.id, reference=item.reference, loan_id=item.loan_id, customer_id=item.customer_id, proposed_settlement_date=item.proposed_settlement_date, status=item.status, quoted_amount=item.quoted_amount, quote_expires_at=item.quote_expires_at, reason=item.reason, created_at=item.created_at)
        output.append({**payload.model_dump(), "loan_reference": db.get(Loan, item.loan_id).reference if db.get(Loan, item.loan_id) else None, "customer_name": f"{db.get(User, item.customer_id).first_name} {db.get(User, item.customer_id).last_name}".strip() if db.get(User, item.customer_id) else "Customer"})
    return output


@app.post("/api/v1/admin/settled-loans/requests/{request_id}/review", response_model=SettlementRequestOut)
def review_settlement_request(request_id: int, payload: dict, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.requests.review")
    request = db.get(SettlementRequest, request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Settlement request not found")
    action = str(payload.get("action", "")).lower()
    if action not in {"approve", "reject"}:
        raise HTTPException(status_code=422, detail="Review action must be approve or reject")
    request.status = "approved" if action == "approve" else "rejected"
    if action == "approve":
        loan = db.get(Loan, request.loan_id)
        if not loan:
            raise HTTPException(status_code=404, detail="Loan not found")
        request.quoted_amount = _settlement_components(db, loan)["balance"]
        request.calculation_json = json.dumps({"basis": "current authoritative loan outstanding balances", "policy_status": "institutional early-settlement policy not configured", "review_note": payload.get("reason", "Approved for settlement quote review")})
    audit(db, user.id, f"loan.settlement.request.{request.status}", "settlement_request", request.reference, str(payload.get("reason", "")))
    db.commit(); db.refresh(request)
    return request


@app.post("/api/v1/admin/settled-loans/reconcile")
def reconcile_zero_balance_loans(auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.finalize")
    assessed = 0
    finalized = 0
    for loan in db.scalars(select(Loan).where(Loan.status.in_(("active", "overdue")))):
        assessed += 1
        settlement = _assess_and_finalize_settlement(db, loan, user.id)
        if settlement:
            finalized += 1
    if finalized:
        audit(db, user.id, "loan.settlement.reconciled", "loan_settlement", None, f"Assessed {assessed} active/overdue loans; finalized {finalized} zero-balance loans")
    db.commit()
    return {"assessed": assessed, "finalized": finalized}


def _create_settlement_request(db: Session, loan_id: int, requested_by: User, proposed_date: str, reason: str) -> SettlementRequest:
    ensure_module_enabled(db, requested_by, "settled-loans", "customer" if requested_by.role == "customer" else "admin")
    loan = db.get(Loan, loan_id)
    if not loan or loan.customer_id != requested_by.id and requested_by.role == "customer": raise HTTPException(status_code=404, detail="Loan not found")
    if loan.status not in {"active", "overdue"}: raise HTTPException(status_code=409, detail="Only active or overdue loans can receive a settlement request")
    if requested_by.role != "customer": ensure_permission(db, requested_by, "settled_loans.requests.create", "settled_loans.requests.review", any_permission=True)
    components = _settlement_components(db, loan)
    calculation = {"basis": "current authoritative loan outstanding balances", "policy_status": "institutional early-settlement policy not configured", "principal": str(loan.principal_outstanding), "interest": str(loan.interest_outstanding), "fees": str(sum((max(Decimal("0"), (item.fee_due or 0) - (item.fee_paid or 0)) for item in loan.installments), Decimal("0"))), "penalties": str(sum((max(Decimal("0"), (item.penalty_due or 0) - (item.penalty_paid or 0)) for item in loan.installments), Decimal("0")))}
    quoted_amount = components["balance"]
    request = SettlementRequest(reference=f"SREQ-{secrets.token_hex(6).upper()}", loan_id=loan.id, customer_id=loan.customer_id, requested_by_id=requested_by.id, proposed_settlement_date=proposed_date, reason=reason, status="pending_review", quoted_amount=quoted_amount, calculation_json=json.dumps(calculation))
    db.add(request); audit(db, requested_by.id, "loan.settlement.requested", "settlement_request", request.reference, reason or "Early settlement request")
    return request


@app.post("/api/v1/admin/settled-loans/requests", response_model=SettlementRequestOut, status_code=201)
def create_admin_settlement_request(payload: SettlementRequestIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "settled-loans", "admin")
    request = _create_settlement_request(db, payload.loan_id, user, payload.proposed_settlement_date, payload.reason)
    db.commit(); db.refresh(request)
    return request


@app.get("/api/v1/admin/settled-loans/{settlement_id}")
def admin_settled_loan_detail(settlement_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.view")
    settlement = db.get(LoanSettlement, settlement_id)
    if not settlement or not _settlement_scope_allowed(db, user, settlement.customer_id): raise HTTPException(status_code=404, detail="Settlement record not found")
    loan = db.get(Loan, settlement.loan_id)
    repayments = list(db.scalars(select(Repayment).where(Repayment.loan_id == settlement.loan_id).order_by(Repayment.received_at)))
    return {**_settlement_payload(db, settlement), "loan": LoanOut.model_validate(loan) if loan else None, "installments": [InstallmentOut.model_validate(item).model_dump() for item in loan.installments] if loan else [], "repayments": [_repayment_out(item).model_dump() for item in repayments], "documents": [{"id": item.id, "reference": item.reference, "document_type": item.document_type, "status": item.status, "generated_at": item.generated_at.isoformat()} for item in db.scalars(select(SettlementDocument).where(SettlementDocument.settlement_id == settlement.id).order_by(SettlementDocument.generated_at.desc()))]}


@app.post("/api/v1/customer/settlement-requests", response_model=SettlementRequestOut, status_code=201)
def create_customer_settlement_request(payload: SettlementRequestIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    if user.role != "customer": raise HTTPException(status_code=403, detail="Customer access required")
    request = _create_settlement_request(db, payload.loan_id, user, payload.proposed_settlement_date, payload.reason)
    db.commit(); db.refresh(request)
    return request


@app.get("/api/v1/customer/settled-loans")
def customer_settled_loans(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer": raise HTTPException(status_code=403, detail="Customer access required")
    ensure_module_enabled(db, user, "settled-loans", "customer")
    return [_settlement_payload(db, item) for item in db.scalars(select(LoanSettlement).where(LoanSettlement.customer_id == user.id).order_by(LoanSettlement.settlement_date.desc(), LoanSettlement.id.desc()))]


@app.get("/api/v1/customer/settled-loans/{settlement_id}")
def customer_settled_loan_detail(settlement_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer": raise HTTPException(status_code=403, detail="Customer access required")
    ensure_module_enabled(db, user, "settled-loans", "customer")
    settlement = db.get(LoanSettlement, settlement_id)
    if not settlement or settlement.customer_id != user.id: raise HTTPException(status_code=404, detail="Settlement record not found")
    loan = db.get(Loan, settlement.loan_id)
    repayments = list(db.scalars(select(Repayment).where(Repayment.loan_id == settlement.loan_id).order_by(Repayment.received_at)))
    return {**_settlement_payload(db, settlement), "loan": LoanOut.model_validate(loan) if loan else None, "installments": [InstallmentOut.model_validate(item).model_dump() for item in loan.installments] if loan else [], "repayments": [_repayment_out(item).model_dump() for item in repayments], "documents": [{"id": item.id, "reference": item.reference, "document_type": item.document_type, "status": item.status, "generated_at": item.generated_at.isoformat()} for item in db.scalars(select(SettlementDocument).where(SettlementDocument.settlement_id == settlement.id).order_by(SettlementDocument.generated_at.desc()))]}


@app.get("/api/v1/admin/settled-loans/{settlement_id}/statement")
def settlement_statement(settlement_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "customer" if user.role == "customer" else "admin")
    settlement = db.get(LoanSettlement, settlement_id)
    if user.role == "customer":
        if not settlement or settlement.customer_id != user.id: raise HTTPException(status_code=404, detail="Settlement record not found")
    else:
        ensure_permission(db, user, "settled_loans.documents.download", "settled_loans.view", any_permission=True)
        if not settlement or not _settlement_scope_allowed(db, user, settlement.customer_id): raise HTTPException(status_code=404, detail="Settlement record not found")
    payload = _settlement_payload(db, settlement)
    snapshot = {key: payload[key] for key in ("reference", "customer_name", "customer_reference", "loan_reference", "product_name", "original_principal", "principal_repaid", "interest_repaid", "fees_repaid", "penalties_repaid", "total_repaid", "outstanding_balance", "settlement_type", "settlement_date")}
    document_row = db.scalar(select(SettlementDocument).where(SettlementDocument.settlement_id == settlement.id, SettlementDocument.document_type == "settlement_statement"))
    if not document_row:
        document_row = SettlementDocument(settlement_id=settlement.id, reference=f"STD-{secrets.token_hex(6).upper()}", document_type="settlement_statement", snapshot_json=json.dumps(snapshot))
        db.add(document_row); db.commit()
    import pymupdf as fitz
    document = fitz.open(); page = document.new_page(width=595, height=842)
    lines = ["ATBRIDGE LOAN", "SETTLEMENT STATEMENT", "", f"Statement reference: {document_row.reference}", f"Customer: {payload['customer_name']}", f"Customer reference: {payload['customer_reference'] or 'Not available'}", f"Loan reference: {payload['loan_reference']}", f"Loan product: {payload['product_name']}", f"Original principal: NGN {Decimal(payload['original_principal']):,.2f}", f"Principal repaid: NGN {Decimal(payload['principal_repaid']):,.2f}", f"Interest repaid: NGN {Decimal(payload['interest_repaid']):,.2f}", f"Fees and penalties: NGN {(Decimal(payload['fees_repaid']) + Decimal(payload['penalties_repaid'])):,.2f}", f"Total verified repayments: NGN {Decimal(payload['total_repaid']):,.2f}", f"Settlement type: {payload['settlement_type'].replace('_', ' ').title()}", f"Settlement date: {payload['settlement_date']}", f"Final collectible balance: NGN {Decimal(payload['outstanding_balance']):,.2f}", "", "This statement reflects verified records held by Atbridge Loan."]
    page.insert_textbox((55, 55, 540, 780), "\n".join(lines), fontsize=11, fontname="helv", lineheight=1.35)
    return Response(content=document.tobytes(), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=Atbridge-Settlement-{settlement.reference}.pdf"})


def _clearance_file_response(settlement: LoanSettlement) -> FileResponse:
    with SessionLocal() as document_db:
        document = document_db.scalar(select(SettlementDocument).where(SettlementDocument.settlement_id == settlement.id, SettlementDocument.document_type == "clearance_letter"))
    if not document or not document.storage_name:
        raise HTTPException(status_code=404, detail="Clearance letter is not available")
    base = Path(settings.document_storage_path).resolve()
    path = (base / document.storage_name).resolve()
    if base not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Clearance letter is not available")
    return FileResponse(path, media_type=document.mime_type or "application/pdf", filename=f"Atbridge-Clearance-{settlement.reference}.pdf")


@app.get("/api/v1/admin/settled-loans/{settlement_id}/clearance-letter")
def admin_settlement_clearance_letter(settlement_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "settled-loans", "admin")
    settlement = db.get(LoanSettlement, settlement_id)
    if not settlement or not _settlement_scope_allowed(db, user, settlement.customer_id):
        raise HTTPException(status_code=404, detail="Settlement record not found")
    ensure_permission(db, user, "settled_loans.documents.download", "settled_loans.view", any_permission=True)
    return _clearance_file_response(settlement)


@app.get("/api/v1/customer/settled-loans/{settlement_id}/statement")
def customer_settlement_statement(settlement_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer": raise HTTPException(status_code=403, detail="Customer access required")
    ensure_module_enabled(db, user, "settled-loans", "customer")
    settlement = db.get(LoanSettlement, settlement_id)
    if not settlement or settlement.customer_id != user.id: raise HTTPException(status_code=404, detail="Settlement record not found")
    return settlement_statement(settlement_id, user, db)


@app.get("/api/v1/customer/settled-loans/{settlement_id}/clearance-letter")
def customer_settlement_clearance_letter(settlement_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "customer": raise HTTPException(status_code=403, detail="Customer access required")
    ensure_module_enabled(db, user, "settled-loans", "customer")
    settlement = db.get(LoanSettlement, settlement_id)
    if not settlement or settlement.customer_id != user.id: raise HTTPException(status_code=404, detail="Settlement record not found")
    return _clearance_file_response(settlement)


@app.post("/api/v1/admin/loans/{loan_id}/settle", response_model=LoanOut)
def settle_loan(loan_id: int, payload: ApplicationActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "settled-loans", "admin")
    ensure_permission(db, user, "settled_loans.finalize")
    loan = db.get(Loan, loan_id)
    if not loan:
        raise HTTPException(status_code=404, detail="Loan not found")
    if loan.status == "settled":
        return loan
    settlement = _assess_and_finalize_settlement(db, loan, user.id)
    if not settlement:
        raise HTTPException(status_code=409, detail="Loan cannot be settled until all verified obligations and payment checks pass")
    db.commit()
    db.refresh(loan)
    return loan


@app.post("/api/v1/loans/{loan_id}/interest-adjustments", response_model=InterestAdjustmentOut, status_code=201)
def propose_interest_adjustment(loan_id: int, payload: InterestAdjustmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    ensure_module_enabled(db, user, "interest-adjustments", "admin")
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
    ensure_module_enabled(db, user, "interest-adjustments", "admin")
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
    ensure_module_enabled(db, user, "interest-adjustments", "admin")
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
        _post_financial_entry(db, source_type="interest_adjustment", source_id=str(adjustment.id), description=f"Interest adjustment for {loan.reference}", actor_id=user.id, lines=lines)
    adjustment.status = "applied"
    adjustment.applied_at = datetime.now(timezone.utc)
    audit(db, user.id, "interest_adjustment.applied", "interest_adjustment", str(adjustment.id))
    db.commit()
    db.refresh(adjustment)
    return adjustment


@app.get("/api/v1/admin/modules", response_model=list[ModuleOut])
def admin_modules(_: User = Depends(require_roles("super_admin")), db: Session = Depends(get_db)):
    return list(db.scalars(select(Module).order_by(Module.display_order, Module.module_name)))


@app.post("/api/v1/admin/modules/bulk-update", response_model=list[ModuleOut])
def admin_modules_bulk_update(payload: ModuleBulkUpdateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin")(user)
    modules = list(db.scalars(select(Module).where(Module.id.in_(payload.module_ids)).with_for_update()))
    if len(modules) != len(set(payload.module_ids)):
        raise HTTPException(status_code=404, detail="One or more modules were not found")
    try:
        for module in modules:
            update_module(db, module, user, {"operational_status": payload.operational_status}, payload.reason)
        db.commit()
        return modules
    except HTTPException:
        db.rollback()
        raise


@app.get("/api/v1/admin/modules/{module_id}", response_model=ModuleOut)
def admin_module_detail(module_id: int, _: User = Depends(require_roles("super_admin")), db: Session = Depends(get_db)):
    module = db.get(Module, module_id)
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    return module


@app.patch("/api/v1/admin/modules/{module_id}", response_model=ModuleOut)
def admin_module_update(module_id: int, payload: ModuleUpdateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_roles("super_admin")(user)
    module = db.get(Module, module_id)
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    try:
        update_module(db, module, user, payload.model_dump(exclude_none=True), payload.reason)
        db.commit()
        db.refresh(module)
        return module
    except HTTPException:
        db.rollback()
        raise


@app.get("/api/v1/admin/modules/{module_id}/dependencies")
def admin_module_dependencies(module_id: int, _: User = Depends(require_roles("super_admin")), db: Session = Depends(get_db)):
    module = db.get(Module, module_id)
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    dependencies = list(db.scalars(select(ModuleDependency).where(ModuleDependency.module_id == module_id)))
    dependency_ids = [item.dependency_module_id for item in dependencies]
    return [{"module_id": item.id, "module_key": item.module_key, "module_name": item.module_name, "dependency_type": next(dep.dependency_type for dep in dependencies if dep.dependency_module_id == item.id)} for item in db.scalars(select(Module).where(Module.id.in_(dependency_ids))).all()]


@app.get("/api/v1/admin/modules/{module_id}/history", response_model=list[ModuleHistoryOut])
def admin_module_history(module_id: int, _: User = Depends(require_roles("super_admin")), db: Session = Depends(get_db)):
    if not db.get(Module, module_id):
        raise HTTPException(status_code=404, detail="Module not found")
    return list(db.scalars(select(ModuleHistory).where(ModuleHistory.module_id == module_id).order_by(ModuleHistory.created_at.desc()).limit(100)))


@app.get("/api/v1/modules/availability", response_model=list[ModuleAvailabilityOut])
def module_availability(portal: str = "customer", user: User = Depends(current_user), db: Session = Depends(get_db)):
    if portal not in {"admin", "customer"}:
        raise HTTPException(status_code=422, detail="Portal must be admin or customer")
    modules = list(db.scalars(select(Module).order_by(Module.display_order, Module.module_name)))
    result = []
    for module in modules:
        supports_portal = module.supports_admin_portal if portal == "admin" else module.supports_customer_portal
        if not supports_portal:
            continue
        available, reason = availability(db, module, user, portal)
        result.append(ModuleAvailabilityOut(module_key=module.module_key, module_name=module.module_name, portal=portal, available=available, reason=reason, operational_status=module.operational_status, implementation_status=module.implementation_status, admin_route=module.admin_route, customer_route=module.customer_route, parent_module_id=module.parent_module_id))
    return result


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
        pending_kyc=db.scalar(
            select(func.count(User.id))
            .select_from(User)
            .outerjoin(KycReview, KycReview.customer_id == User.id)
            .outerjoin(OnboardingSubmission, OnboardingSubmission.customer_id == User.id)
            .outerjoin(CustomerProfile, CustomerProfile.user_id == User.id)
            .where(
                User.role == "customer",
                or_(KycReview.id.is_not(None), OnboardingSubmission.id.is_not(None), CustomerProfile.kyc_status.in_(("verified", "rejected", "additional_information", "reverification_required", "under_review"))),
                func.coalesce(KycReview.status, CustomerProfile.kyc_status, "pending") == "pending",
            )
        ) or 0,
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
    ensure_module_enabled(db, user, "credit-assessment", "admin")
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
    ensure_module_enabled(db, user, "credit-assessment", "admin")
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
    ensure_module_enabled(db, user, "credit-assessment", "admin")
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
    ensure_module_enabled(db, user, "credit-assessment", "admin")
    ensure_permission(db, user, "credit_assessment.view")
    assessment = db.get(CreditAssessment, assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Credit assessment not found")
    return assessment_payload(db, assessment)


@app.get("/api/v1/admin/credit-assessments/{assessment_id}/report")
def admin_credit_assessment_report(assessment_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "credit-assessment", "admin")
    ensure_permission(db, user, "credit_assessment.report", "credit_assessment.view", any_permission=True)
    assessment = db.get(CreditAssessment, assessment_id)
    if not assessment:
        raise HTTPException(status_code=404, detail="Credit assessment not found")
    return Response(content=render_credit_assessment_pdf(db, assessment), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{assessment.reference}.pdf"'})


@app.get("/api/v1/admin/loan-applications/{application_id}/credit-assessment")
def admin_application_credit_assessment(application_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ensure_module_enabled(db, user, "credit-assessment", "admin")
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
    ensure_module_enabled(db, user, "credit-assessment", "admin")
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
    ensure_module_enabled(db, user, "credit-assessment", "admin")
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
    ensure_module_enabled(db, user, "credit-assessment", "admin")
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
