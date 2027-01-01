"""Feature registry, effective availability and module administration services."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .dependencies import has_permission
from .models import AuditEvent, Module, ModuleDependency, ModuleHistory, User


MODULE_DEFINITIONS: tuple[dict[str, Any], ...] = (
    {"key": "customer-management", "name": "Customer Management", "description": "Customer records, onboarding and customer servicing.", "category": "customer", "icon": "users", "admin_route": "/admin/customers", "admin": True, "customer": True, "order": 10, "protected": True},
    {"key": "customers", "name": "Customers", "description": "Customer directory and profiles.", "parent": "customer-management", "category": "customer", "icon": "users", "admin_route": "/admin/customers", "admin": True, "order": 11, "permission": "customers.view", "protected": True},
    {"key": "kyc", "name": "KYC Management", "description": "Identity, verification documents and review workflow.", "parent": "customer-management", "category": "customer", "icon": "badge-check", "admin_route": "/admin/kyc", "customer_route": "/customer/kyc", "admin": True, "customer": True, "order": 12, "permission": "kyc.dashboard.view", "protected": True},
    {"key": "financial-operations", "name": "Financial Operations", "description": "Transactions, teller operations and account servicing.", "category": "finance", "icon": "wallet", "admin_route": "/admin/transactions", "admin": True, "customer": True, "order": 20},
    {"key": "transactions", "name": "Transactions", "description": "Financial transaction operations.", "parent": "financial-operations", "category": "finance", "icon": "arrow-left-right", "admin_route": "/admin/transactions", "admin": True, "order": 21, "permission": "accounting.dashboard.view"},
    {"key": "teller-operations", "name": "Teller Operations", "description": "Teller and branch cash operations.", "parent": "financial-operations", "category": "finance", "icon": "landmark", "admin_route": "/admin/teller", "admin": True, "order": 22, "permission": "repayments.view"},
    {"key": "savings-thrift", "name": "Savings", "description": "Savings products and servicing.", "parent": "financial-operations", "category": "finance", "icon": "piggy-bank", "admin_route": "/admin/savings", "customer_route": "/customer/savings", "admin": True, "customer": True, "order": 23, "permission": "customers.view"},
    {"key": "thrift-management", "name": "Thrift Management", "description": "Individual and rotational thrift plans, contributions and payouts.", "category": "finance", "icon": "repeat", "admin_route": "/admin/thrift", "customer_route": "/customer/thrift", "admin": True, "customer": True, "order": 24, "permission": "thrift.view"},
    {"key": "thrift-dashboard", "name": "Thrift Dashboard", "description": "Thrift operations overview.", "parent": "thrift-management", "category": "finance", "icon": "layout-dashboard", "admin_route": "/admin/thrift", "admin": True, "order": 24, "permission": "thrift.view"},
    {"key": "thrift-packages", "name": "Thrift Packages", "description": "Configure versioned individual and rotational packages.", "parent": "thrift-management", "category": "finance", "icon": "package", "admin_route": "/admin/thrift/packages", "admin": True, "order": 25, "permission": "thrift.packages.view"},
    {"key": "thrift-individual", "name": "Individual Thrift", "description": "View individual thrift plans.", "parent": "thrift-management", "category": "finance", "icon": "user", "admin_route": "/admin/thrift/individual", "admin": True, "order": 26, "permission": "thrift.accounts.view"},
    {"key": "thrift-groups", "name": "Rotation Groups", "description": "Manage rotational thrift groups and allocations.", "parent": "thrift-management", "category": "finance", "icon": "users", "admin_route": "/admin/thrift/groups", "admin": True, "order": 27, "permission": "thrift.groups.view"},
    {"key": "thrift-members", "name": "Thrift Members", "description": "View and service enrolled thrift members.", "parent": "thrift-management", "category": "finance", "icon": "users-round", "admin_route": "/admin/thrift/members", "admin": True, "order": 28, "permission": "thrift.members.manage"},
    {"key": "thrift-enrolment", "name": "Enrol Thrift Member", "description": "Staff-assisted thrift enrolment.", "parent": "thrift-management", "category": "finance", "icon": "user-plus", "admin_route": "/admin/thrift/enrol", "admin": True, "order": 29, "permission": "thrift.enrol"},
    {"key": "thrift-schedule", "name": "Rotation Schedule", "description": "Contribution and payout schedules.", "parent": "thrift-management", "category": "finance", "icon": "calendar", "admin_route": "/admin/thrift/schedule", "admin": True, "order": 30, "permission": "thrift.accounts.view"},
    {"key": "thrift-contributions", "name": "Contributions", "description": "Record and verify contributions.", "parent": "thrift-management", "category": "finance", "icon": "receipt", "admin_route": "/admin/thrift/contributions", "admin": True, "order": 31, "permission": "thrift.contributions.view"},
    {"key": "thrift-outstanding", "name": "Outstanding Contributions", "description": "Monitor overdue and outstanding contributions.", "parent": "thrift-management", "category": "finance", "icon": "alert-circle", "admin_route": "/admin/thrift/outstanding", "admin": True, "order": 32, "permission": "thrift.contributions.view"},
    {"key": "thrift-payouts", "name": "Payout Management", "description": "Review and confirm thrift payouts.", "parent": "thrift-management", "category": "finance", "icon": "banknote", "admin_route": "/admin/thrift/payouts", "admin": True, "order": 33, "permission": "thrift.payouts.view"},
    {"key": "thrift-completed", "name": "Completed Plans", "description": "Completed thrift plans and settlements.", "parent": "thrift-management", "category": "finance", "icon": "check-circle", "admin_route": "/admin/thrift/completed", "admin": True, "order": 34, "permission": "thrift.accounts.view"},
    {"key": "thrift-reports", "name": "Thrift Reports", "description": "Thrift operational and financial reports.", "parent": "thrift-management", "category": "finance", "icon": "bar-chart", "admin_route": "/admin/thrift/reports", "admin": True, "order": 35, "permission": "thrift.reports.view"},
    {"key": "thrift-settings", "name": "Thrift Settings", "description": "Thrift operational settings and controls.", "parent": "thrift-management", "category": "finance", "icon": "settings", "admin_route": "/admin/thrift/settings", "admin": True, "order": 36, "permission": "thrift.settings.manage"},
    {"key": "loan-management", "name": "Loan Management", "description": "Loan products, applications, approvals and servicing.", "category": "lending", "icon": "layers", "admin_route": "/admin/loans", "customer_route": "/customer/loans", "admin": True, "customer": True, "order": 30},
    {"key": "loan-products", "name": "Loan Products", "description": "Versioned lending products and terms.", "parent": "loan-management", "category": "lending", "icon": "package", "admin_route": "/admin/loan-products", "customer_route": "/customer/loan-products", "admin": True, "customer": True, "order": 31, "permission": "loan_products.view"},
    {"key": "loan-applications", "name": "Loan Applications", "description": "Customer and staff-assisted loan applications.", "parent": "loan-management", "category": "lending", "icon": "file-text", "admin_route": "/admin/loan-applications", "customer_route": "/customer/loan-applications", "admin": True, "customer": True, "order": 32, "permission": "applications.view"},
    {"key": "credit-assessment", "name": "Credit Assessment", "description": "Assessment rules, review and advisory outputs.", "parent": "loan-management", "category": "lending", "icon": "clipboard-check", "admin_route": "/admin/credit-assessment", "admin": True, "order": 33, "permission": "credit_assessment.view"},
    {"key": "loan-approvals", "name": "Loan Approvals", "description": "Shared approval queue and decisions.", "parent": "loan-management", "category": "lending", "icon": "check-circle", "admin_route": "/admin/loan-approvals", "admin": True, "order": 34, "permission": "loan_approvals.view"},
    {"key": "offer-letters", "name": "Offer Letters", "description": "Offer templates, versions and customer offers.", "parent": "loan-management", "category": "lending", "icon": "mail", "admin_route": "/admin/offer-letters", "customer_route": "/customer/offer-letters", "admin": True, "customer": True, "order": 35, "permission": "loan_offers.view"},
    {"key": "loan-disbursements", "name": "Loan Disbursements", "description": "Authorized loan disbursement operations.", "parent": "loan-management", "category": "lending", "icon": "send", "admin_route": "/admin/loan-disbursements", "admin": True, "order": 36, "permission": "loan_disbursements.view"},
    {"key": "active-loans", "name": "Active Loans", "description": "Active loan servicing and balances.", "parent": "loan-management", "category": "lending", "icon": "activity", "admin_route": "/admin/active-loans", "customer_route": "/customer/active-loans", "admin": True, "customer": True, "order": 37, "permission": "active_loans.view", "protected": True},
    {"key": "repayments", "name": "Repayments", "description": "Repayment recording, verification and reconciliation.", "parent": "loan-management", "category": "lending", "icon": "receipt", "admin_route": "/admin/repayments", "customer_route": "/customer/repayment-history", "admin": True, "customer": True, "order": 38, "permission": "repayments.view", "protected": True},
    {"key": "loan-recovery", "name": "Loan Recovery", "description": "Recovery cases and follow-up activity.", "parent": "loan-management", "category": "collections", "icon": "phone-call", "admin_route": "/admin/loan-recovery", "admin": True, "order": 39, "permission": "loan_recovery.view"},
    {"key": "settled-loans", "name": "Settled Loans", "description": "Settlement and closed loan records.", "parent": "loan-management", "category": "lending", "icon": "archive", "admin_route": "/admin/settled-loans", "customer_route": "/customer/settled-loans", "admin": True, "customer": True, "order": 40, "permission": "settled_loans.view"},
    {"key": "property-financing", "name": "Property Financing", "description": "Property financing products and applications.", "category": "lending", "icon": "building", "admin_route": "/admin/property", "customer_route": "/property", "admin": True, "customer": True, "order": 50, "permission": "loan_products.view"},
    {"key": "collections", "name": "Collections", "description": "Assigned collection work, evidence, remittances and reports.", "category": "collections", "icon": "users-round", "admin_route": "/admin/collections", "admin": True, "order": 60, "permission": "collections.dashboard.view"},
    {"key": "communication-management", "name": "Communication Management", "description": "Customer notifications, repayment reminders, templates and delivery history.", "category": "operations", "icon": "messages-square", "admin_route": "/admin/communication", "admin": True, "order": 65, "permission": "communication.dashboard.view"},
    {"key": "accounting", "name": "Accounting & General Ledger", "description": "Chart of accounts, journals and reconciliation.", "category": "finance", "icon": "book-open", "admin_route": "/admin/gl", "admin": True, "order": 70, "permission": "accounting.dashboard.view", "protected": True},
    {"key": "reports", "name": "Reports", "description": "Operational and financial reporting.", "category": "reporting", "icon": "bar-chart", "admin_route": "/admin/reports", "admin": True, "order": 80, "permission": "accounting.reports.view"},
    {"key": "administration", "name": "Administration", "description": "Staff, roles, permissions and system configuration.", "category": "system", "icon": "settings", "admin_route": "/admin/settings", "admin": True, "order": 90, "protected": True},
    {"key": "administrators", "name": "Administrators", "description": "Staff accounts and operational access.", "parent": "administration", "category": "system", "icon": "user-cog", "admin_route": "/admin/administrators", "admin": True, "order": 91, "permission": "staff.view", "protected": True},
    {"key": "roles-permissions", "name": "Roles & Permissions", "description": "Role and permission assignments.", "parent": "administration", "category": "system", "icon": "shield", "admin_route": "/admin/roles", "admin": True, "order": 92, "permission": "roles.manage", "protected": True},
    {"key": "module-management", "name": "Module Management", "description": "Control module visibility and operational availability.", "parent": "administration", "category": "system", "icon": "toggle-right", "admin_route": "/admin/settings/modules/module-management", "admin": True, "order": 93, "permission": "modules.manage", "protected": True},
    {"key": "security", "name": "Security & Audit", "description": "Authentication, access controls and audit history.", "parent": "administration", "category": "system", "icon": "lock", "admin_route": "/admin/settings/security", "admin": True, "order": 94, "permission": "audit.view", "protected": True},
    {"key": "interest-adjustments", "name": "Interest Adjustment", "description": "Controlled individual-loan interest adjustment workflow.", "parent": "loan-management", "category": "lending", "icon": "sliders", "admin_route": "/admin/interest-adjustments", "admin": True, "order": 41, "permission": "interest_adjustments.view", "operational": "enabled", "enabled": False},
    {"key": "customer-accounts", "name": "Accounts", "description": "Customer account overview and balances.", "category": "customer", "icon": "wallet", "customer_route": "/customer/accounts", "customer": True, "order": 101, "protected": True},
    {"key": "customer-transactions", "name": "Transactions", "description": "Customer transaction history.", "category": "customer", "icon": "list", "customer_route": "/customer/transactions", "customer": True, "order": 102},
    {"key": "customer-funding", "name": "Fund Account", "description": "Customer account funding.", "category": "customer", "icon": "plus-circle", "customer_route": "/customer/fund", "customer": True, "order": 103},
    {"key": "customer-withdrawals", "name": "Withdraw", "description": "Customer withdrawal requests.", "category": "customer", "icon": "arrow-up-right", "customer_route": "/customer/withdraw", "customer": True, "order": 104},
    {"key": "customer-transfers", "name": "Send Money", "description": "Customer transfers to beneficiaries.", "category": "customer", "icon": "send", "customer_route": "/customer/send", "customer": True, "order": 105},
    {"key": "customer-bills", "name": "Bills", "description": "Customer bill payment.", "category": "customer", "icon": "receipt", "customer_route": "/customer/bills", "customer": True, "order": 106},
    {"key": "customer-beneficiaries", "name": "Beneficiaries", "description": "Saved transfer beneficiaries.", "category": "customer", "icon": "contact", "customer_route": "/customer/beneficiaries", "customer": True, "order": 107},
    {"key": "customer-statements", "name": "Statements", "description": "Customer account statements.", "category": "customer", "icon": "file-text", "customer_route": "/customer/statements", "customer": True, "order": 108},
    {"key": "customer-security", "name": "Security", "description": "Customer security settings.", "category": "customer", "icon": "shield-check", "customer_route": "/customer/security", "customer": True, "order": 109, "protected": True},
    {"key": "customer-support", "name": "Support", "description": "Customer help and support.", "category": "customer", "icon": "help-circle", "customer_route": "/customer/support", "customer": True, "order": 110},
)


# These modules describe existing obligations, not new lending. Their own
# controls remain authoritative, but they may continue to operate while the
# loan-management parent is paused for new applications/disbursements.
SERVICING_MODULES = {"active-loans", "repayments", "settled-loans"}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def seed_modules(db: Session) -> None:
    existing = {module.module_key: module for module in db.scalars(select(Module)).all()}
    for definition in MODULE_DEFINITIONS:
        module = existing.get(definition["key"])
        if module is None:
            module = Module(
                module_key=definition["key"],
                module_name=definition["name"],
                description=definition.get("description", ""),
                category=definition.get("category", "operations"),
                icon=definition.get("icon", "grid"),
                admin_route=definition.get("admin_route"),
                customer_route=definition.get("customer_route"),
                supports_admin_portal=bool(definition.get("admin")),
                supports_customer_portal=bool(definition.get("customer")),
                admin_enabled=definition.get("enabled", True),
                customer_enabled=definition.get("enabled", True),
                operational_status=definition.get("operational", "enabled"),
                implementation_status="operational" if definition.get("operational", "enabled") == "enabled" else "partial",
                is_protected=bool(definition.get("protected")),
                display_order=definition.get("order", 0),
                configuration={"permission": definition.get("permission")} if definition.get("permission") else {},
                created_at=utcnow(),
                updated_at=utcnow(),
            )
            db.add(module)
            db.flush()
            existing[module.module_key] = module
        else:
            # Definitions own descriptive metadata; portal flags and status values
            # remain operator-controlled once a row already exists. The legacy
            # Interest Adjustment row was seeded as partial before its existing
            # workflow was integrated with this registry, so upgrade that one
            # readiness marker without changing its disabled operator flag.
            module.module_name = definition["name"]
            module.description = definition.get("description", "")
            module.category = definition.get("category", "operations")
            module.icon = definition.get("icon", "grid")
            module.admin_route = definition.get("admin_route")
            module.customer_route = definition.get("customer_route")
            module.supports_admin_portal = bool(definition.get("admin"))
            module.supports_customer_portal = bool(definition.get("customer"))
            module.is_protected = bool(definition.get("protected"))
            module.display_order = definition.get("order", 0)
            if module.module_key == "interest-adjustments" and module.implementation_status == "partial":
                module.implementation_status = "operational"
                if module.operational_status == "partial":
                    module.operational_status = "enabled"
    for definition in MODULE_DEFINITIONS:
        module = existing[definition["key"]]
        parent = existing.get(definition.get("parent"))
        if module.parent_module_id != (parent.id if parent else None):
            module.parent_module_id = parent.id if parent else None
    db.flush()
    for definition in MODULE_DEFINITIONS:
        module = existing[definition["key"]]
        permission = definition.get("permission")
        if permission:
            module.configuration = {**(module.configuration or {}), "permission": permission}
    dependency_map = {
        "loan-applications": ("loan-products",),
        "loan-approvals": ("loan-applications",),
        "loan-disbursements": ("loan-approvals",),
    }
    dependency_rows = db.scalars(select(ModuleDependency)).all()
    desired_dependencies = {(existing[module_key].id, existing[dependency_key].id) for module_key, dependency_keys in dependency_map.items() for dependency_key in dependency_keys}
    for dependency in dependency_rows:
        if (dependency.module_id, dependency.dependency_module_id) not in desired_dependencies:
            db.delete(dependency)
    existing_dependencies = {(item.module_id, item.dependency_module_id) for item in dependency_rows if (item.module_id, item.dependency_module_id) in desired_dependencies}
    for module_key, dependency_keys in dependency_map.items():
        for dependency_key in dependency_keys:
            pair = (existing[module_key].id, existing[dependency_key].id)
            if pair not in existing_dependencies:
                db.add(ModuleDependency(module_id=pair[0], dependency_module_id=pair[1]))
                existing_dependencies.add(pair)
    db.commit()


def _module_map(db: Session) -> dict[str, Module]:
    return {item.module_key: item for item in db.scalars(select(Module)).all()}


def _dependency_keys(db: Session, module: Module) -> list[str]:
    dependencies = db.scalars(select(ModuleDependency).where(ModuleDependency.module_id == module.id)).all()
    modules = {item.id: item.module_key for item in db.scalars(select(Module).where(Module.id.in_([item.dependency_module_id for item in dependencies]))).all()} if dependencies else {}
    return [modules[item.dependency_module_id] for item in dependencies if item.dependency_module_id in modules]


def availability(db: Session, module: Module, user: User, portal: str, trail: set[int] | None = None, check_permission: bool = True) -> tuple[bool, str]:
    trail = set(trail or ())
    if module.id in trail:
        return False, "Module dependency cycle detected"
    trail.add(module.id)
    if portal == "admin" and not module.supports_admin_portal:
        return False, "Not available in the admin portal"
    if portal == "customer" and not module.supports_customer_portal:
        return False, "Not available in the customer portal"
    enabled = module.admin_enabled if portal == "admin" else module.customer_enabled
    if not enabled or module.operational_status == "disabled":
        return False, "Module is disabled"
    if module.operational_status == "restricted":
        return False, "Module is restricted"
    if module.implementation_status != "operational":
        return False, "Module is not operational"
    permission = (module.configuration or {}).get("permission")
    if portal == "admin" and check_permission and permission and not has_permission(db, user, permission):
        return False, "Insufficient permission"
    if module.parent_module_id:
        parent = db.get(Module, module.parent_module_id)
        if parent:
            # Existing loans and repayment/settlement records remain serviceable
            # when the parent is paused for new lending. A disabled child or an
            # unavailable portal still fails above, so this is not a bypass for
            # the servicing module itself.
            if not (module.module_key in SERVICING_MODULES and parent.module_key == "loan-management"):
                parent_available, reason = availability(db, parent, user, portal, trail.copy(), check_permission=check_permission)
                if not parent_available:
                    return False, f"Parent module unavailable: {reason}"
    for key in _dependency_keys(db, module):
        dependency = _module_map(db).get(key)
        if dependency:
            dependency_supported = dependency.supports_admin_portal if portal == "admin" else dependency.supports_customer_portal
            if not dependency_supported and dependency.operational_status == "enabled" and dependency.implementation_status == "operational":
                continue
            dependency_available, reason = availability(db, dependency, user, portal, trail.copy(), check_permission=False)
            if not dependency_available:
                return False, f"Dependency unavailable: {reason}"
    return True, "Available"


def operational_for_portal(db: Session, module: Module, portal: str, trail: set[int] | None = None) -> bool:
    """Check public operational state without requiring an authenticated user."""
    trail = set(trail or ())
    if module.id in trail:
        return False
    trail.add(module.id)
    supports = module.supports_admin_portal if portal == "admin" else module.supports_customer_portal
    enabled = module.admin_enabled if portal == "admin" else module.customer_enabled
    if not supports or not enabled or module.operational_status != "enabled" or module.implementation_status != "operational":
        return False
    if module.parent_module_id:
        parent = db.get(Module, module.parent_module_id)
        if parent and not (module.module_key in SERVICING_MODULES and parent.module_key == "loan-management"):
            return operational_for_portal(db, parent, portal, trail)
    return True


def module_snapshot(module: Module) -> dict[str, Any]:
    return {
        "id": module.id,
        "module_key": module.module_key,
        "module_name": module.module_name,
        "description": module.description,
        "parent_module_id": module.parent_module_id,
        "category": module.category,
        "icon": module.icon,
        "admin_route": module.admin_route,
        "customer_route": module.customer_route,
        "supports_admin_portal": module.supports_admin_portal,
        "supports_customer_portal": module.supports_customer_portal,
        "admin_enabled": module.admin_enabled,
        "customer_enabled": module.customer_enabled,
        "operational_status": module.operational_status,
        "implementation_status": module.implementation_status,
        "is_protected": module.is_protected,
        "display_order": module.display_order,
        "version": module.version,
        "updated_at": module.updated_at,
        "created_at": module.created_at,
    }


def _history_snapshot(module: Module) -> dict[str, Any]:
    snapshot = module_snapshot(module)
    for field in ("created_at", "updated_at"):
        value = snapshot.get(field)
        if isinstance(value, datetime):
            snapshot[field] = value.isoformat()
    return snapshot


def update_module(db: Session, module: Module, actor: User, changes: dict[str, Any], reason: str) -> Module:
    if not reason.strip():
        raise HTTPException(status_code=422, detail="A reason is required for module changes")
    if changes.get("expected_version") is not None and module.version != changes["expected_version"]:
        raise HTTPException(status_code=409, detail="Module changed since it was loaded; refresh and try again")
    if module.is_protected and (
        changes.get("operational_status") == "disabled"
        or changes.get("admin_enabled") is False
        or changes.get("customer_enabled") is False
    ):
        raise HTTPException(status_code=409, detail="Protected modules cannot be disabled")
    if changes.get("operational_status") == "enabled" and module.implementation_status != "operational":
        raise HTTPException(status_code=409, detail="A non-operational module cannot be enabled")
    previous = _history_snapshot(module)
    for field in ("admin_enabled", "customer_enabled", "operational_status"):
        if field in changes and changes[field] is not None:
            setattr(module, field, changes[field])
    module.updated_by_id = actor.id
    module.version += 1
    module.updated_at = utcnow()
    current = _history_snapshot(module)
    db.add(ModuleHistory(module_id=module.id, actor_id=actor.id, action="updated", previous_configuration=previous, new_configuration=current, reason=reason.strip()))
    db.add(AuditEvent(actor_id=actor.id, action="module.updated", entity_type="module", entity_id=str(module.id), details=reason.strip()))
    db.flush()
    return module


def ensure_module_enabled(db: Session, user: User, module_key: str, portal: str = "admin") -> None:
    module = db.scalar(select(Module).where(Module.module_key == module_key))
    if not module:
        raise HTTPException(status_code=503, detail="Module configuration is unavailable")
    # Endpoint authorization remains the route's responsibility. This central
    # check blocks disabled/restricted/unready modules without converting a
    # missing role permission into a misleading module-unavailable response.
    available, reason = availability(db, module, user, portal, check_permission=False)
    if not available:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=reason)
