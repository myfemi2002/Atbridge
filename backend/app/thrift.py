"""Individual and rotational thrift operations.

The thrift domain is intentionally isolated from loans and savings. It reuses
the existing user/session, module-availability, collection-agent and audit
infrastructure, but owns its own schedules, verification and payout records.
"""

from __future__ import annotations

import calendar
import json
import secrets
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .db import get_db
from .dependencies import current_user, has_permission, require_csrf, require_permissions
from .models import (
    AuditEvent,
    ThriftAccount,
    ThriftContribution,
    ThriftContributionAllocation,
    ThriftContributionSchedule,
    ThriftDefaultRecord,
    ThriftGroupMember,
    ThriftPackage,
    ThriftPackageVersion,
    ThriftPayout,
    ThriftRotationGroup,
    ThriftRotationSchedule,
    User,
)
from .module_management import ensure_module_enabled
from .schemas import ThriftActionIn, ThriftContributionIn, ThriftEnrolmentIn, ThriftPackageIn


router = APIRouter(prefix="/api/v1", tags=["thrift"])
MONEY = Decimal("0.01")
ADMIN_MODULE = "thrift-management"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def money(value: Decimal | int | float | str | None) -> Decimal:
    return Decimal(str(value or "0")).quantize(MONEY, rounding=ROUND_HALF_UP)


def parse_day(value: str | None, fallback: date | None = None) -> date:
    if not value:
        return fallback or date.today()
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid date: {value}") from exc


def add_period(start: date, frequency: str, periods: int = 1) -> date:
    if frequency == "daily":
        return start + timedelta(days=periods)
    if frequency == "weekly":
        return start + timedelta(days=periods * 7)
    if frequency == "fortnightly":
        return start + timedelta(days=periods * 14)
    month = start.month - 1 + periods
    year = start.year + month // 12
    month = month % 12 + 1
    return date(year, month, min(start.day, calendar.monthrange(year, month)[1]))


def require_admin(db: Session, user: User, permission: str) -> None:
    ensure_module_enabled(db, user, ADMIN_MODULE, "admin")
    if not has_permission(db, user, permission):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permission")


def require_customer_module(db: Session, user: User) -> None:
    ensure_module_enabled(db, user, ADMIN_MODULE, "customer")


def audit(db: Session, actor_id: int | None, action: str, entity_type: str, entity_id: int | str | None, details: str = "") -> None:
    db.add(AuditEvent(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=str(entity_id) if entity_id is not None else None, details=details))


def snapshot(package: ThriftPackage) -> dict:
    return {
        "name": package.name,
        "description": package.description,
        "thrift_type": package.thrift_type,
        "default_amount": str(package.default_amount),
        "allow_custom_amount": package.allow_custom_amount,
        "minimum_amount": str(package.minimum_amount),
        "maximum_amount": str(package.maximum_amount),
        "frequency": package.frequency,
        "contribution_periods": package.contribution_periods,
        "participant_capacity": package.participant_capacity,
        "automatic_group_creation": package.automatic_group_creation,
        "service_charge_percent": str(package.service_charge_percent),
        "grace_period_days": package.grace_period_days,
        "enrolment_mode": package.enrolment_mode,
        "branch": package.branch,
        "registration_open": package.registration_open,
        "registration_close": package.registration_close,
        "rotation_start_date": package.rotation_start_date,
        "payment_methods": json.loads(package.payment_methods_json or "[]"),
        "eligibility": json.loads(package.eligibility_json or "{}"),
        "terms": package.terms,
    }


def package_payload(package: ThriftPackage) -> dict:
    data = snapshot(package)
    data.update({"id": package.id, "reference": package.reference, "status": package.status, "version": package.version, "created_at": package.created_at})
    return data


def group_member_count(db: Session, group_id: int) -> int:
    return int(db.scalar(select(func.count(ThriftGroupMember.id)).where(ThriftGroupMember.group_id == group_id)) or 0)


def account_payload(db: Session, account: ThriftAccount) -> dict:
    verified = money(db.scalar(select(func.coalesce(func.sum(ThriftContribution.amount), 0)).where(ThriftContribution.account_id == account.id, ThriftContribution.verification_status == "verified", ThriftContribution.reversed_at.is_(None))))
    schedules = db.scalars(select(ThriftContributionSchedule).where(ThriftContributionSchedule.account_id == account.id).order_by(ThriftContributionSchedule.expected_date, ThriftContributionSchedule.period_number)).all()
    outstanding = sum((max(money(item.expected_amount) - money(item.verified_amount), Decimal("0")) for item in schedules if item.expected_date <= date.today().isoformat()), Decimal("0"))
    next_due = next((item.expected_date for item in schedules if item.expected_date >= date.today().isoformat() and money(item.verified_amount) < money(item.expected_amount)), None)
    package = db.get(ThriftPackage, account.package_id)
    group = db.get(ThriftRotationGroup, account.group_id) if account.group_id else None
    member = db.scalar(select(ThriftGroupMember).where(ThriftGroupMember.account_id == account.id)) if group else None
    member_count = group_member_count(db, group.id) if group else None
    group_progress = round((member_count / group.capacity) * 100, 2) if group and group.capacity else None
    lifecycle = account.status
    next_action = "Continue with your scheduled contributions."
    can_make_contribution = account.status in {"active", "matured"}
    if group:
        if (member_count or 0) < group.capacity:
            lifecycle = "awaiting_members"
            next_action = f"Waiting for {group.capacity - (member_count or 0)} more participant{'s' if group.capacity - (member_count or 0) != 1 else ''}."
            can_make_contribution = False
        elif group.allocation_status != "allocated":
            lifecycle = "awaiting_eligibility"
            next_action = "Your group is full and is awaiting eligibility confirmation."
            can_make_contribution = False
        elif group.start_date and parse_day(group.start_date) > date.today():
            lifecycle = "awaiting_commencement"
            next_action = f"Your rotation is scheduled to commence on {group.start_date}."
            can_make_contribution = False
        else:
            lifecycle = "in_progress"
            next_action = "Your next contribution is ready when the due date arrives."
    if next_due and can_make_contribution:
        next_action = f"Make your contribution for the period due {next_due}."
    expected_gross = money(group.contribution_amount * group.capacity) if group else None
    service_charge = money(expected_gross * package.service_charge_percent / Decimal("100")) if expected_gross is not None and package else None
    rotation_items = db.scalars(select(ThriftRotationSchedule).where(ThriftRotationSchedule.group_id == group.id).order_by(ThriftRotationSchedule.rotation_number)).all() if group else []
    my_rotation = next((item for item in rotation_items if member and item.recipient_member_id == member.id), None)
    current_rotation = max((item.rotation_number for item in rotation_items if item.period_start <= date.today().isoformat()), default=0)
    return {
        "id": account.id,
        "reference": account.reference,
        "customer_id": account.customer_id,
        "package_id": account.package_id,
        "group_id": account.group_id,
        "thrift_type": account.thrift_type,
        "contribution_amount": money(account.contribution_amount),
        "frequency": account.frequency,
        "contribution_periods": account.contribution_periods,
        "target_amount": money(account.target_amount),
        "start_date": account.start_date,
        "maturity_date": account.maturity_date,
        "status": account.status,
        "verified_contributions": verified,
        "outstanding_due": money(outstanding),
        "next_due_date": next_due,
        "package_name": package.name if package else None,
        "package_reference": package.reference if package else None,
        "group_reference": group.reference if group else None,
        "group_status": group.status if group else None,
        "group_allocation_status": group.allocation_status if group else None,
        "required_members": group.capacity if group else None,
        "confirmed_members": member_count,
        "available_members": max(group.capacity - (member_count or 0), 0) if group else None,
        "group_progress_percent": group_progress,
        "group_start_date": group.start_date if group else None,
        "rotation_position": member.payout_position if member else None,
        "expected_gross_payout": expected_gross,
        "approved_charges": service_charge,
        "expected_net_payout": money(expected_gross - service_charge) if expected_gross is not None and service_charge is not None else None,
        "number_of_rotations": len(rotation_items) if group else None,
        "current_rotation": current_rotation if group else None,
        "expected_payout_date": my_rotation.payout_date if my_rotation else None,
        "payout_status": my_rotation.payout_status if my_rotation else None,
        "lifecycle_status": lifecycle,
        "next_action": next_action,
        "can_make_contribution": can_make_contribution,
        "created_at": account.created_at,
    }


def group_payload(db: Session, group: ThriftRotationGroup) -> dict:
    return {
        "id": group.id,
        "reference": group.reference,
        "package_id": group.package_id,
        "package_version": group.package_version,
        "branch": group.branch,
        "capacity": group.capacity,
        "member_count": group_member_count(db, group.id),
        "contribution_amount": money(group.contribution_amount),
        "frequency": group.frequency,
        "registration_close": group.registration_close,
        "start_date": group.start_date,
        "status": group.status,
        "allocation_status": group.allocation_status,
        "allocation_locked": group.allocation_locked,
    }


def package_window_open(package: ThriftPackage) -> bool:
    today = date.today()
    return (not package.registration_open or today >= parse_day(package.registration_open)) and (not package.registration_close or today <= parse_day(package.registration_close))


def get_package(db: Session, package_id: int) -> ThriftPackage:
    package = db.get(ThriftPackage, package_id)
    if not package:
        raise HTTPException(status_code=404, detail="Thrift package not found")
    return package


def get_account(db: Session, account_id: int, user: User | None = None) -> ThriftAccount:
    account = db.get(ThriftAccount, account_id)
    if not account or (user is not None and account.customer_id != user.id):
        raise HTTPException(status_code=404, detail="Thrift account not found")
    return account


def make_group(db: Session, package: ThriftPackage, actor_id: int | None, start_date: str | None = None, auto_created: bool = False) -> ThriftRotationGroup:
    group = ThriftRotationGroup(reference="pending", package_id=package.id, package_version=package.version, branch=package.branch, capacity=package.participant_capacity or 2, contribution_amount=money(package.default_amount), frequency=package.frequency, registration_close=package.registration_close, start_date=start_date or package.rotation_start_date, auto_created=auto_created, created_by_id=actor_id, created_at=now_utc(), updated_at=now_utc())
    db.add(group)
    db.flush()
    group.reference = f"ATB-THR-GRP-{group.id:06d}"
    return group


def create_schedules(db: Session, account: ThriftAccount, start: date) -> None:
    for period in range(1, account.contribution_periods + 1):
        due = add_period(start, account.frequency, period - 1)
        db.add(ThriftContributionSchedule(account_id=account.id, group_id=account.group_id, period_number=period, rotation_number=period if account.thrift_type == "rotational" else None, expected_date=due.isoformat(), expected_amount=money(account.contribution_amount), verified_amount=Decimal("0"), status="upcoming", created_at=now_utc()))


def enrol(db: Session, actor: User, payload: ThriftEnrolmentIn, customer: User) -> ThriftAccount:
    package = db.scalar(select(ThriftPackage).where(ThriftPackage.id == payload.package_id).with_for_update())
    if not package:
        raise HTTPException(status_code=404, detail="Thrift package not found")
    if package.status != "published":
        raise HTTPException(status_code=409, detail="This thrift package is not open for enrolment")
    if not package_window_open(package):
        raise HTTPException(status_code=409, detail="This package is outside its enrolment window")
    if not payload.accept_terms:
        raise HTTPException(status_code=422, detail="You must accept the package terms")
    amount = money(payload.contribution_amount or package.default_amount)
    minimum = money(package.minimum_amount)
    maximum = money(package.maximum_amount)
    if not package.allow_custom_amount and amount != money(package.default_amount):
        raise HTTPException(status_code=422, detail="This package uses a fixed contribution amount")
    if amount < minimum or amount > maximum:
        raise HTTPException(status_code=422, detail="Contribution amount is outside the package range")
    existing_account = db.scalar(select(ThriftAccount).where(ThriftAccount.customer_id == customer.id, ThriftAccount.package_id == package.id, ThriftAccount.status.in_(["active", "matured"])))
    if existing_account:
        raise HTTPException(status_code=409, detail="Customer already has an active thrift account for this package")
    start = parse_day(payload.start_date or package.rotation_start_date)
    group = None
    if package.thrift_type == "rotational":
        if payload.group_id:
            group = db.get(ThriftRotationGroup, payload.group_id)
            if not group or group.package_id != package.id:
                raise HTTPException(status_code=404, detail="Rotation group not found")
        else:
            groups = db.scalars(select(ThriftRotationGroup).where(ThriftRotationGroup.package_id == package.id, ThriftRotationGroup.status == "open_for_enrolment", ThriftRotationGroup.allocation_locked.is_(False)).order_by(ThriftRotationGroup.id)).all()
            group = next((item for item in groups if group_member_count(db, item.id) < item.capacity), None)
            if not group and not package.automatic_group_creation:
                raise HTTPException(status_code=409, detail="No recruiting rotation group is available")
            if not group:
                group = make_group(db, package, actor.id, payload.start_date, True)
        if group.status != "open_for_enrolment" or group_member_count(db, group.id) >= group.capacity:
            raise HTTPException(status_code=409, detail="This rotation group is full or closed")
        start = parse_day(group.start_date or start.isoformat())
    target = amount * package.contribution_periods
    maturity = add_period(start, package.frequency, package.contribution_periods)
    account = ThriftAccount(reference="pending", customer_id=customer.id, package_id=package.id, package_version=package.version, group_id=group.id if group else None, thrift_type=package.thrift_type, contribution_amount=amount, frequency=package.frequency, contribution_periods=package.contribution_periods, target_amount=money(target), start_date=start.isoformat(), maturity_date=maturity.isoformat(), status="active", terms_accepted_at=now_utc(), collection_agent_id=payload.collection_agent_id, created_by_id=actor.id, created_at=now_utc(), updated_at=now_utc())
    db.add(account)
    db.flush()
    account.reference = f"ATB-THR-{package.thrift_type[:3].upper()}-{account.id:06d}"
    create_schedules(db, account, start)
    if group:
        member = ThriftGroupMember(group_id=group.id, customer_id=customer.id, account_id=account.id, status="confirmed", joined_at=now_utc(), confirmed_at=now_utc())
        db.add(member)
        db.flush()
        if group_member_count(db, group.id) >= group.capacity:
            group.status = "full"
            allocate_group_schedule(db, group, actor.id)
    return account


@router.get("/admin/thrift/dashboard")
def admin_dashboard(user: User = Depends(require_permissions("thrift.view")), db: Session = Depends(get_db)):
    require_admin(db, user, "thrift.view")
    packages = int(db.scalar(select(func.count(ThriftPackage.id))) or 0)
    accounts = int(db.scalar(select(func.count(ThriftAccount.id)).where(ThriftAccount.status == "active")) or 0)
    groups = int(db.scalar(select(func.count(ThriftRotationGroup.id)).where(ThriftRotationGroup.status.in_(["open_for_enrolment", "full", "awaiting_commencement"]))) or 0)
    pending = int(db.scalar(select(func.count(ThriftContribution.id)).where(ThriftContribution.verification_status == "pending")) or 0)
    outstanding = money(db.scalar(select(func.coalesce(func.sum(ThriftContributionSchedule.expected_amount - ThriftContributionSchedule.verified_amount), 0)).where(ThriftContributionSchedule.expected_date <= date.today().isoformat())))
    return {"packages": packages, "active_accounts": accounts, "open_groups": groups, "pending_contributions": pending, "outstanding_due": outstanding}


@router.get("/admin/thrift/packages")
def admin_packages(user: User = Depends(require_permissions("thrift.packages.view")), db: Session = Depends(get_db)):
    require_admin(db, user, "thrift.packages.view")
    return [package_payload(item) for item in db.scalars(select(ThriftPackage).order_by(ThriftPackage.created_at.desc())).all()]


@router.post("/admin/thrift/packages", status_code=201)
def create_package(payload: ThriftPackageIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.packages.manage")
    minimum = money(payload.minimum_amount or payload.default_amount)
    maximum = money(payload.maximum_amount or payload.default_amount)
    package = ThriftPackage(reference="pending", name=payload.name.strip(), description=payload.description.strip(), thrift_type=payload.thrift_type, default_amount=money(payload.default_amount), allow_custom_amount=payload.allow_custom_amount, minimum_amount=minimum, maximum_amount=maximum, frequency=payload.frequency, contribution_periods=payload.contribution_periods, participant_capacity=payload.participant_capacity, automatic_group_creation=payload.automatic_group_creation, service_charge_percent=money(payload.service_charge_percent), grace_period_days=payload.grace_period_days, enrolment_mode=payload.enrolment_mode, branch=payload.branch, registration_open=payload.registration_open, registration_close=payload.registration_close, rotation_start_date=payload.rotation_start_date, payment_methods_json=json.dumps(payload.payment_methods), eligibility_json=json.dumps(payload.eligibility), terms=payload.terms, created_by_id=user.id, updated_by_id=user.id, created_at=now_utc(), updated_at=now_utc())
    db.add(package)
    db.flush()
    package.reference = f"ATB-THR-PKG-{package.id:06d}"
    db.add(ThriftPackageVersion(package_id=package.id, version=1, snapshot_json=json.dumps(snapshot(package), default=str), created_by_id=user.id, created_at=now_utc()))
    audit(db, user.id, "thrift.package.created", "thrift_package", package.id)
    db.commit()
    return package_payload(package)


@router.post("/admin/thrift/packages/{package_id}/publish")
def publish_package(package_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.packages.manage")
    package = get_package(db, package_id)
    if package.status == "archived":
        raise HTTPException(status_code=409, detail="Archived packages cannot be published")
    package.status = "published"
    package.updated_by_id = user.id
    package.updated_at = now_utc()
    audit(db, user.id, "thrift.package.published", "thrift_package", package.id)
    db.commit()
    return package_payload(package)


@router.get("/admin/thrift/packages/{package_id}")
def admin_package_detail(package_id: int, user: User = Depends(require_permissions("thrift.packages.view")), db: Session = Depends(get_db)):
    require_admin(db, user, "thrift.packages.view")
    return package_payload(get_package(db, package_id))


@router.patch("/admin/thrift/packages/{package_id}")
def update_package(package_id: int, payload: ThriftPackageIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.packages.manage")
    package = get_package(db, package_id)
    if package.status != "draft":
        raise HTTPException(status_code=409, detail="Only draft packages can be edited; duplicate the package to create a new version")
    minimum = money(payload.minimum_amount or payload.default_amount)
    maximum = money(payload.maximum_amount or payload.default_amount)
    for field, value in {
        "name": payload.name.strip(), "description": payload.description.strip(), "thrift_type": payload.thrift_type,
        "default_amount": money(payload.default_amount), "allow_custom_amount": payload.allow_custom_amount,
        "minimum_amount": minimum, "maximum_amount": maximum, "frequency": payload.frequency,
        "contribution_periods": payload.contribution_periods, "participant_capacity": payload.participant_capacity,
        "automatic_group_creation": payload.automatic_group_creation, "service_charge_percent": money(payload.service_charge_percent),
        "grace_period_days": payload.grace_period_days, "enrolment_mode": payload.enrolment_mode, "branch": payload.branch,
        "registration_open": payload.registration_open, "registration_close": payload.registration_close,
        "rotation_start_date": payload.rotation_start_date, "payment_methods_json": json.dumps(payload.payment_methods),
        "eligibility_json": json.dumps(payload.eligibility), "terms": payload.terms,
    }.items():
        setattr(package, field, value)
    package.updated_by_id = user.id
    package.updated_at = now_utc()
    version = db.scalar(select(func.max(ThriftPackageVersion.version)).where(ThriftPackageVersion.package_id == package.id)) or package.version
    package.version = int(version)
    version_record = db.scalar(select(ThriftPackageVersion).where(ThriftPackageVersion.package_id == package.id, ThriftPackageVersion.version == package.version))
    if version_record:
        version_record.snapshot_json = json.dumps(snapshot(package), default=str)
        version_record.created_by_id = user.id
        version_record.created_at = now_utc()
    else:
        db.add(ThriftPackageVersion(package_id=package.id, version=package.version, snapshot_json=json.dumps(snapshot(package), default=str), created_by_id=user.id, created_at=now_utc()))
    audit(db, user.id, "thrift.package.updated", "thrift_package", package.id)
    db.commit()
    return package_payload(package)


@router.post("/admin/thrift/packages/{package_id}/duplicate", status_code=201)
def duplicate_package(package_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.packages.manage")
    source = get_package(db, package_id)
    duplicate = ThriftPackage(reference="pending", name=f"{source.name} (Copy)", description=source.description, thrift_type=source.thrift_type, default_amount=source.default_amount, allow_custom_amount=source.allow_custom_amount, minimum_amount=source.minimum_amount, maximum_amount=source.maximum_amount, frequency=source.frequency, contribution_periods=source.contribution_periods, participant_capacity=source.participant_capacity, automatic_group_creation=source.automatic_group_creation, service_charge_percent=source.service_charge_percent, grace_period_days=source.grace_period_days, enrolment_mode=source.enrolment_mode, branch=source.branch, registration_open=source.registration_open, registration_close=source.registration_close, rotation_start_date=source.rotation_start_date, payment_methods_json=source.payment_methods_json, eligibility_json=source.eligibility_json, terms=source.terms, created_by_id=user.id, updated_by_id=user.id, created_at=now_utc(), updated_at=now_utc())
    db.add(duplicate)
    db.flush()
    duplicate.reference = f"ATB-THR-PKG-{duplicate.id:06d}"
    db.add(ThriftPackageVersion(package_id=duplicate.id, version=1, snapshot_json=json.dumps(snapshot(duplicate), default=str), created_by_id=user.id, created_at=now_utc()))
    audit(db, user.id, "thrift.package.duplicated", "thrift_package", duplicate.id, f"source_package_id={source.id}")
    db.commit()
    return package_payload(duplicate)


def change_package_status(package_id: int, target_status: str, actor_id: int, db: Session) -> dict:
    package = get_package(db, package_id)
    if package.status == "archived" and target_status != "archived":
        raise HTTPException(status_code=409, detail="Archived packages cannot be reopened")
    if target_status == "published" and package.status not in {"draft", "closed"}:
        raise HTTPException(status_code=409, detail="Only draft or closed packages can be opened for enrolment")
    if target_status == "closed" and package.status != "published":
        raise HTTPException(status_code=409, detail="Only published packages can close enrolment")
    if target_status == "archived" and package.status not in {"draft", "closed"}:
        raise HTTPException(status_code=409, detail="Close enrolment before archiving a package")
    package.status = target_status
    package.updated_by_id = actor_id
    package.updated_at = now_utc()
    audit(db, actor_id, f"thrift.package.{target_status}", "thrift_package", package.id)
    db.commit()
    return package_payload(package)


@router.post("/admin/thrift/packages/{package_id}/close-enrolment")
def close_package_enrolment(package_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.packages.manage")
    return change_package_status(package_id, "closed", user.id, db)


@router.post("/admin/thrift/packages/{package_id}/reopen-enrolment")
def reopen_package_enrolment(package_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.packages.manage")
    return change_package_status(package_id, "published", user.id, db)


@router.post("/admin/thrift/packages/{package_id}/archive")
def archive_package(package_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.packages.manage")
    return change_package_status(package_id, "archived", user.id, db)


@router.get("/admin/thrift/groups")
def admin_groups(user: User = Depends(require_permissions("thrift.groups.view")), db: Session = Depends(get_db)):
    require_admin(db, user, "thrift.groups.view")
    return [group_payload(db, item) for item in db.scalars(select(ThriftRotationGroup).order_by(ThriftRotationGroup.created_at.desc())).all()]


def allocate_group_schedule(db: Session, group: ThriftRotationGroup, actor_id: int | None) -> list[dict]:
    """Create one immutable random schedule once a group is full.

    The package row is locked by enrolment before this helper is called, and
    the group row is locked by the admin retry endpoint. The existing schedule
    is returned on every later call, making retries safe and idempotent.
    """
    existing = db.scalars(select(ThriftRotationSchedule).where(ThriftRotationSchedule.group_id == group.id).order_by(ThriftRotationSchedule.rotation_number)).all()
    if group.allocation_status == "allocated" or existing:
        return [schedule_payload(item) for item in existing]
    members = db.scalars(select(ThriftGroupMember).where(ThriftGroupMember.group_id == group.id, ThriftGroupMember.status == "confirmed").order_by(ThriftGroupMember.id)).all()
    if len(members) != group.capacity:
        raise HTTPException(status_code=409, detail="The group must be full before allocation")
    if any(member.payout_position is not None for member in members):
        raise HTTPException(status_code=409, detail="The group has a partial allocation and requires controlled review")
    shuffled = list(members)
    secrets.SystemRandom().shuffle(shuffled)
    start = parse_day(group.start_date)
    created_at = now_utc()
    for position, member in enumerate(shuffled, start=1):
        member.payout_position = position
        due = add_period(start, group.frequency, position - 1)
        db.add(ThriftRotationSchedule(group_id=group.id, rotation_number=position, period_start=due.isoformat(), due_date=due.isoformat(), payout_date=due.isoformat(), recipient_member_id=member.id, expected_per_member=money(group.contribution_amount), expected_gross=money(group.contribution_amount * group.capacity), outstanding_amount=money(group.contribution_amount * group.capacity), created_at=created_at))
    group.allocation_status = "allocated"
    group.allocation_locked = True
    group.status = "awaiting_commencement"
    audit(db, actor_id, "thrift.group.allocated", "thrift_rotation_group", group.id, "Server-side random allocation")
    db.flush()
    return [schedule_payload(item) for item in db.scalars(select(ThriftRotationSchedule).where(ThriftRotationSchedule.group_id == group.id).order_by(ThriftRotationSchedule.rotation_number)).all()]


@router.post("/admin/thrift/groups/{group_id}/allocate")
def allocate_group(group_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.groups.manage")
    group = db.scalar(select(ThriftRotationGroup).where(ThriftRotationGroup.id == group_id).with_for_update())
    if not group:
        raise HTTPException(status_code=404, detail="Rotation group not found")
    schedules = allocate_group_schedule(db, group, user.id)
    db.commit()
    return {"group": group_payload(db, group), "schedules": schedules}


def schedule_payload(item: ThriftRotationSchedule | ThriftContributionSchedule) -> dict:
    return {key: getattr(item, key) for key in ("id", "period_number", "rotation_number", "expected_date", "expected_amount", "verified_amount", "status") if hasattr(item, key)} | {key: getattr(item, key) for key in ("group_id", "period_start", "due_date", "payout_date", "recipient_member_id", "expected_per_member", "expected_gross", "verified_group_collection", "outstanding_amount", "payout_status") if hasattr(item, key)}


@router.get("/admin/thrift/accounts")
def admin_accounts(user: User = Depends(require_permissions("thrift.accounts.view")), db: Session = Depends(get_db), search: str | None = Query(default=None)):
    require_admin(db, user, "thrift.accounts.view")
    query = select(ThriftAccount).order_by(ThriftAccount.created_at.desc())
    if search:
        query = query.where(ThriftAccount.reference.ilike(f"%{search}%"))
    return [account_payload(db, item) for item in db.scalars(query).all()]


@router.post("/admin/thrift/enrol")
def admin_enrol(payload: ThriftEnrolmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.enrol")
    customer = db.get(User, payload.customer_id or user.id)
    if not customer or not customer.is_active:
        raise HTTPException(status_code=404, detail="Customer not found")
    account = enrol(db, user, payload, customer)
    audit(db, user.id, "thrift.account.enrolled", "thrift_account", account.id)
    db.commit()
    return account_payload(db, account)


@router.get("/admin/thrift/contributions")
def admin_contributions(user: User = Depends(require_permissions("thrift.contributions.view")), db: Session = Depends(get_db), pending_only: bool = False):
    require_admin(db, user, "thrift.contributions.view")
    query = select(ThriftContribution).order_by(ThriftContribution.created_at.desc())
    if pending_only:
        query = query.where(ThriftContribution.verification_status == "pending")
    return [contribution_payload(item) for item in db.scalars(query).all()]


def contribution_payload(item: ThriftContribution) -> dict:
    return {"id": item.id, "reference": item.reference, "customer_id": item.customer_id, "account_id": item.account_id, "group_id": item.group_id, "amount": money(item.amount), "payment_date": item.payment_date, "payment_method": item.payment_method, "transaction_reference": item.transaction_reference, "verification_status": item.verification_status, "notes": item.notes, "created_at": item.created_at}


def record_contribution(db: Session, actor: User, customer: User, payload: ThriftContributionIn) -> ThriftContribution:
    existing = db.scalar(select(ThriftContribution).where(ThriftContribution.idempotency_key == payload.idempotency_key))
    if existing:
        if existing.customer_id != customer.id or existing.account_id != payload.account_id:
            raise HTTPException(status_code=409, detail="Idempotency key is already in use")
        return existing
    account = get_account(db, payload.account_id, customer)
    if account.status not in {"active", "matured"}:
        raise HTTPException(status_code=409, detail="This thrift account is not accepting contributions")
    if account.group_id:
        group = db.get(ThriftRotationGroup, account.group_id)
        if not group:
            raise HTTPException(status_code=409, detail="The rotation group is unavailable")
        member_count = group_member_count(db, group.id)
        if member_count < group.capacity:
            raise HTTPException(status_code=409, detail="Contributions will be available after the rotation group is full")
        if group.allocation_status != "allocated":
            raise HTTPException(status_code=409, detail="The rotation group is awaiting eligibility confirmation")
        if group.start_date and parse_day(group.start_date) > date.today():
            raise HTTPException(status_code=409, detail="Contributions will be available when the rotation commences")
    contribution = ThriftContribution(reference="pending", idempotency_key=payload.idempotency_key, customer_id=customer.id, account_id=account.id, group_id=account.group_id, amount=money(payload.amount), payment_date=payload.payment_date or date.today().isoformat(), payment_method=payload.payment_method, transaction_reference=payload.transaction_reference, supporting_evidence=payload.supporting_evidence, collection_agent_id=payload.collection_agent_id, recorded_by_id=actor.id, verification_status="pending", notes=payload.notes, created_at=now_utc())
    db.add(contribution)
    db.flush()
    contribution.reference = f"ATB-THR-CON-{contribution.id:08d}"
    return contribution


@router.post("/customer/thrift/contributions", status_code=201)
def customer_contribution(payload: ThriftContributionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer_module(db, user)
    item = record_contribution(db, user, user, payload)
    audit(db, user.id, "thrift.contribution.recorded", "thrift_contribution", item.id)
    db.commit()
    return contribution_payload(item)


@router.post("/admin/thrift/contributions", status_code=201)
def admin_record_contribution(payload: ThriftContributionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.contributions.record")
    account = db.get(ThriftAccount, payload.account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Thrift account not found")
    customer = db.get(User, account.customer_id)
    item = record_contribution(db, user, customer, payload)
    audit(db, user.id, "thrift.contribution.recorded", "thrift_contribution", item.id)
    db.commit()
    return contribution_payload(item)


def allocate_contribution(db: Session, item: ThriftContribution) -> None:
    remaining = money(item.amount)
    schedules = db.scalars(select(ThriftContributionSchedule).where(ThriftContributionSchedule.account_id == item.account_id, ThriftContributionSchedule.status != "paid").order_by(ThriftContributionSchedule.expected_date, ThriftContributionSchedule.period_number).with_for_update()).all()
    for schedule in schedules:
        if remaining <= 0:
            break
        available = max(money(schedule.expected_amount) - money(schedule.verified_amount), Decimal("0"))
        allocation = min(remaining, available)
        if allocation <= 0:
            continue
        schedule.verified_amount = money(schedule.verified_amount + allocation)
        schedule.status = "paid" if money(schedule.verified_amount) >= money(schedule.expected_amount) else "partially_paid"
        db.add(ThriftContributionAllocation(contribution_id=item.id, schedule_id=schedule.id, amount=allocation, created_at=now_utc()))
        remaining -= allocation


@router.post("/admin/thrift/contributions/{contribution_id}/verify")
def verify_contribution(contribution_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.contributions.verify")
    item = db.scalar(select(ThriftContribution).where(ThriftContribution.id == contribution_id).with_for_update())
    if not item:
        raise HTTPException(status_code=404, detail="Contribution not found")
    if item.verification_status == "verified":
        return contribution_payload(item)
    if item.verification_status != "pending":
        raise HTTPException(status_code=409, detail="Only pending contributions can be verified")
    item.verification_status = "verified"
    item.verified_by_id = user.id
    item.verified_at = now_utc()
    allocate_contribution(db, item)
    audit(db, user.id, "thrift.contribution.verified", "thrift_contribution", item.id)
    db.commit()
    return contribution_payload(item)


@router.post("/admin/thrift/contributions/{contribution_id}/reject")
def reject_contribution(contribution_id: int, payload: ThriftActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.contributions.verify")
    item = db.get(ThriftContribution, contribution_id)
    if not item:
        raise HTTPException(status_code=404, detail="Contribution not found")
    if item.verification_status != "pending":
        raise HTTPException(status_code=409, detail="Only pending contributions can be rejected")
    item.verification_status = "rejected"
    item.notes = f"{item.notes}\n{payload.reason}".strip()
    audit(db, user.id, "thrift.contribution.rejected", "thrift_contribution", item.id, payload.reason)
    db.commit()
    return contribution_payload(item)


@router.get("/admin/thrift/payouts")
def admin_payouts(user: User = Depends(require_permissions("thrift.payouts.view")), db: Session = Depends(get_db)):
    require_admin(db, user, "thrift.payouts.view")
    return [payout_payload(item) for item in db.scalars(select(ThriftPayout).order_by(ThriftPayout.created_at.desc())).all()]


@router.post("/admin/thrift/accounts/{account_id}/payout", status_code=201)
def create_payout(account_id: int, rotation_schedule_id: int | None = Query(default=None), auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.payouts.approve")
    account = get_account(db, account_id)
    package = get_package(db, account.package_id)
    schedule = db.get(ThriftRotationSchedule, rotation_schedule_id) if rotation_schedule_id else None
    if rotation_schedule_id and (not schedule or schedule.group_id != account.group_id):
        raise HTTPException(status_code=404, detail="Rotation schedule not found")
    gross = money(schedule.expected_gross if schedule else account.target_amount)
    existing = db.scalar(select(ThriftPayout).where(ThriftPayout.rotation_schedule_id == schedule.id)) if schedule else None
    if existing:
        return payout_payload(existing)
    if schedule:
        verified_group = money(db.scalar(select(func.coalesce(func.sum(ThriftContribution.amount), 0)).where(ThriftContribution.group_id == account.group_id, ThriftContribution.verification_status == "verified", ThriftContribution.reversed_at.is_(None))))
        if verified_group < gross:
            raise HTTPException(status_code=409, detail="The group has not verified enough contributions for this payout")
        schedule.verified_group_collection = verified_group
        schedule.outstanding_amount = money(max(gross - verified_group, Decimal("0")))
    service_charge = money(gross * money(package.service_charge_percent) / Decimal("100"))
    payout = ThriftPayout(reference="pending", customer_id=account.customer_id, account_id=account.id, group_id=account.group_id, rotation_schedule_id=schedule.id if schedule else None, gross_amount=gross, service_charge=service_charge, net_amount=money(gross - service_charge), status="pending", created_at=now_utc())
    db.add(payout)
    db.flush()
    payout.reference = f"ATB-THR-PAY-{payout.id:08d}"
    audit(db, user.id, "thrift.payout.created", "thrift_payout", payout.id)
    db.commit()
    return payout_payload(payout)


@router.post("/admin/thrift/payouts/{payout_id}/approve")
def approve_payout(payout_id: int, payload: ThriftActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.payouts.approve")
    payout = db.get(ThriftPayout, payout_id)
    if not payout:
        raise HTTPException(status_code=404, detail="Payout not found")
    if payout.status == "confirmed":
        return payout_payload(payout)
    if payout.status != "pending":
        raise HTTPException(status_code=409, detail="Only pending payouts can be approved")
    payout.status = "approved"
    payout.approved_by_id = user.id
    payout.approved_at = now_utc()
    audit(db, user.id, "thrift.payout.approved", "thrift_payout", payout.id, payload.reason)
    db.commit()
    return payout_payload(payout)


@router.post("/admin/thrift/payouts/{payout_id}/confirm")
def confirm_payout(payout_id: int, payload: ThriftActionIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_admin(db, user, "thrift.payouts.confirm")
    payout = db.get(ThriftPayout, payout_id)
    if not payout:
        raise HTTPException(status_code=404, detail="Payout not found")
    if payout.status == "confirmed":
        return payout_payload(payout)
    if payout.status != "approved":
        raise HTTPException(status_code=409, detail="Only approved payouts can be confirmed")
    payout.status = "confirmed"
    payout.confirmed_by_id = user.id
    payout.confirmed_at = now_utc()
    if payout.rotation_schedule_id:
        schedule = db.get(ThriftRotationSchedule, payout.rotation_schedule_id)
        if schedule:
            schedule.payout_status = "paid"
            schedule.status = "completed"
    audit(db, user.id, "thrift.payout.confirmed", "thrift_payout", payout.id, payload.reason)
    db.commit()
    return payout_payload(payout)


def payout_payload(item: ThriftPayout) -> dict:
    return {"id": item.id, "reference": item.reference, "customer_id": item.customer_id, "account_id": item.account_id, "group_id": item.group_id, "rotation_schedule_id": item.rotation_schedule_id, "gross_amount": money(item.gross_amount), "service_charge": money(item.service_charge), "net_amount": money(item.net_amount), "status": item.status, "approved_at": item.approved_at, "confirmed_at": item.confirmed_at, "created_at": item.created_at}


@router.get("/customer/thrift/packages")
def customer_packages(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer_module(db, user)
    return [package_payload(item) for item in db.scalars(select(ThriftPackage).where(ThriftPackage.status == "published").order_by(ThriftPackage.created_at.desc())).all() if package_window_open(item)]


@router.post("/customer/thrift/enrol", status_code=201)
def customer_enrol(payload: ThriftEnrolmentIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    require_customer_module(db, user)
    account = enrol(db, user, payload, user)
    audit(db, user.id, "thrift.account.enrolled", "thrift_account", account.id)
    db.commit()
    return account_payload(db, account)


@router.get("/customer/thrift/accounts")
def customer_accounts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer_module(db, user)
    return [account_payload(db, item) for item in db.scalars(select(ThriftAccount).where(ThriftAccount.customer_id == user.id).order_by(ThriftAccount.created_at.desc())).all()]


@router.get("/customer/thrift/accounts/{account_id}")
def customer_account(account_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    require_customer_module(db, user)
    account = get_account(db, account_id, user)
    schedules = db.scalars(select(ThriftContributionSchedule).where(ThriftContributionSchedule.account_id == account.id).order_by(ThriftContributionSchedule.period_number)).all()
    contributions = db.scalars(select(ThriftContribution).where(ThriftContribution.account_id == account.id).order_by(ThriftContribution.created_at.desc())).all()
    group = db.get(ThriftRotationGroup, account.group_id) if account.group_id else None
    member = db.scalar(select(ThriftGroupMember).where(ThriftGroupMember.account_id == account.id)) if group else None
    rotation_schedule = []
    if group:
        for item in db.scalars(select(ThriftRotationSchedule).where(ThriftRotationSchedule.group_id == group.id).order_by(ThriftRotationSchedule.rotation_number)).all():
            rotation_schedule.append({
                "id": item.id,
                "rotation_number": item.rotation_number,
                "period_start": item.period_start,
                "due_date": item.due_date,
                "payout_date": item.payout_date,
                "expected_per_member": money(item.expected_per_member),
                "expected_gross": money(item.expected_gross),
                "status": item.status,
                "payout_status": item.payout_status,
                "is_my_payout": bool(member and item.recipient_member_id == member.id),
            })
    payouts = db.scalars(select(ThriftPayout).where(ThriftPayout.account_id == account.id).order_by(ThriftPayout.created_at.desc())).all()
    return {
        "account": account_payload(db, account),
        "schedule": [schedule_payload(item) for item in schedules],
        "contributions": [contribution_payload(item) for item in contributions],
        "rotation_schedule": rotation_schedule,
        "payouts": [payout_payload(item) for item in payouts],
    }


@router.get("/admin/thrift/settings")
def thrift_settings(user: User = Depends(require_permissions("thrift.settings.manage")), db: Session = Depends(get_db)):
    require_admin(db, user, "thrift.settings.manage")
    return {"automatic_group_creation": True, "random_allocation": "server-side cryptographic shuffle", "allocation_lock": True, "savings_included": False}


@router.get("/admin/thrift/reports/summary")
def thrift_report_summary(user: User = Depends(require_permissions("thrift.reports.view")), db: Session = Depends(get_db)):
    require_admin(db, user, "thrift.reports.view")
    return {
        "active_accounts": int(db.scalar(select(func.count(ThriftAccount.id)).where(ThriftAccount.status == "active")) or 0),
        "completed_accounts": int(db.scalar(select(func.count(ThriftAccount.id)).where(ThriftAccount.status == "completed")) or 0),
        "verified_contributions": money(db.scalar(select(func.coalesce(func.sum(ThriftContribution.amount), 0)).where(ThriftContribution.verification_status == "verified", ThriftContribution.reversed_at.is_(None)))),
        "confirmed_payouts": money(db.scalar(select(func.coalesce(func.sum(ThriftPayout.net_amount), 0)).where(ThriftPayout.status == "confirmed"))),
        "open_defaults": int(db.scalar(select(func.count(ThriftDefaultRecord.id)).where(ThriftDefaultRecord.status == "open")) or 0),
    }
