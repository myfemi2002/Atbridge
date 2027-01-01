from datetime import datetime, timezone

from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_db
from .models import Permission, Role, RolePermission, SessionRecord, User, UserRole
from .security import token_digest


def current_session(session_id: str | None = Cookie(default=None, alias="atbridge_session"), db: Session = Depends(get_db)) -> tuple[SessionRecord, User]:
    if not session_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    record = db.scalar(select(SessionRecord).where(SessionRecord.token_hash == token_digest(session_id)))
    expiry = record.expires_at.replace(tzinfo=timezone.utc) if record and record.expires_at.tzinfo is None else (record.expires_at if record else None)
    if not record or record.revoked_at or expiry <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired")
    user = db.get(User, record.user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is inactive")
    return record, user


def current_user(session=Depends(current_session)) -> User:
    return session[1]


def require_csrf(x_csrf_token: str | None = Header(default=None), session=Depends(current_session)) -> tuple[SessionRecord, User]:
    record, user = session
    if not x_csrf_token or not secrets_compare(x_csrf_token, record.csrf_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")
    return record, user


def secrets_compare(left: str, right: str) -> bool:
    import secrets

    return secrets.compare_digest(left, right)


def require_roles(*roles: str):
    def dependency(user: User = Depends(current_user)) -> User:
        if user.role != "super_admin" and user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
        return user

    return dependency


CUSTOMER_DIRECTORY_ROLES = frozenset({
    "super_admin",
    "administrator",
    "compliance_officer",
    "loan_officer",
    "credit_officer",
    "approving_officer",
    "management",
})


def normalized_role_code(role: str | None) -> str:
    return (role or "").strip().lower().replace("-", "_").replace(" ", "_")


def require_customer_directory_access():
    """Allow customer-directory readers through legacy or assigned RBAC access.

    Older staff records store their role directly on ``users.role`` while newer
    records can receive roles through ``user_roles``. The directory must support
    both representations without granting access to unrelated staff accounts.
    """

    def dependency(user: User = Depends(current_user), db: Session = Depends(get_db)) -> User:
        if normalized_role_code(user.role) in CUSTOMER_DIRECTORY_ROLES or has_permission(db, user, "customers.view"):
            return user
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")

    return dependency


# These fallbacks keep older development staff rows usable until they are
# assigned a row in user_roles. New staff accounts receive explicit roles and
# permissions through the seeded RBAC tables.
LEGACY_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "super_admin": {"*"},
    "administrator": {"*"},
    "loan_officer": {
        "applications.view", "applications.review", "applications.adjust_interest",
        "applications.forward_for_approval", "applications.request_correction",
    },
    "credit_officer": {
        "applications.view", "applications.review", "applications.adjust_interest",
        "applications.forward_for_approval", "applications.request_correction", "credit_assessment.view", "credit_assessment.view_financial", "credit_assessment.assess", "credit_assessment.recalculate", "credit_assessment.review", "credit_assessment.report",
    },
    "compliance_officer": {"applications.view", "applications.review", "applications.request_correction", "kyc.dashboard.view", "kyc.queue.view", "kyc.customer.view", "kyc.review", "kyc.assign", "kyc.documents.view", "kyc.documents.download", "kyc.documents.verify", "kyc.documents.reject", "kyc.identity.view_sensitive", "kyc.request_information", "kyc.approve", "kyc.reject", "kyc.reverify", "kyc.configuration.view", "kyc.configuration.manage", "kyc.configuration.publish", "kyc.reports.view", "kyc.reports.export", "kyc.audit.view"},
    "kyc_officer": {"customers.view", "kyc.dashboard.view", "kyc.queue.view", "kyc.customer.view", "kyc.review", "kyc.assign", "kyc.documents.view", "kyc.documents.download", "kyc.documents.verify", "kyc.documents.reject", "kyc.identity.view_sensitive", "kyc.request_information", "kyc.approve", "kyc.reject", "kyc.reverify", "kyc.reports.view", "kyc.audit.view"},
    "approving_officer": {
        "applications.view", "applications.review", "applications.adjust_interest",
        "applications.forward_for_approval", "applications.request_correction",
        "loan_approvals.view", "loan_approvals.approve", "loan_approvals.reject", "loan_approvals.return_for_review",
        "credit_assessment.view", "credit_assessment.view_financial", "credit_assessment.review", "credit_assessment.override", "credit_assessment.report",
    },
    "accountant": {"loan_disbursements.view", "loan_disbursements.execute", "active_loans.view", "repayments.view", "repayments.record", "repayments.verify", "repayments.import", "repayments.confirm_import", "repayments.record_remittance", "repayments.verify_remittance", "repayments.reconcile_funds", "repayments.reports", "repayments.export", "repayments.settings", "settled_loans.view"},
    "recovery_officer": {"applications.view", "repayments.view", "loan_recovery.view", "loan_recovery.manage", "settled_loans.view"},
    "collection_agent": {"applications.view", "repayments.view", "repayments.record", "repayments.record_remittance", "loan_recovery.view", "settled_loans.view"},
    "management": {"applications.view", "loan_approvals.view", "loan_offers.view"},
}


def user_permission_codes(db: Session, user: User) -> set[str]:
    if not user.is_active:
        return set()
    if user.role == "super_admin":
        return {"*"}
    role_ids = [item.role_id for item in db.scalars(select(UserRole).where(UserRole.user_id == user.id))]
    if not role_ids:
        return set(LEGACY_ROLE_PERMISSIONS.get(user.role, set()))
    permission_ids = db.scalars(select(RolePermission.permission_id).where(RolePermission.role_id.in_(role_ids)))
    return set(db.scalars(select(Permission.code).where(Permission.id.in_(list(permission_ids)))))


def has_permission(db: Session, user: User, permission: str) -> bool:
    if not user.is_active:
        return False
    codes = user_permission_codes(db, user)
    return "*" in codes or permission in codes


def require_permissions(*permissions: str, any_permission: bool = False):
    def dependency(user: User = Depends(current_user), db: Session = Depends(get_db)) -> User:
        allowed = any(has_permission(db, user, code) for code in permissions) if any_permission else all(has_permission(db, user, code) for code in permissions)
        if not allowed:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")
        return user
    return dependency
