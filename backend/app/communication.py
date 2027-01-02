"""Communication Management API routes."""

from datetime import datetime, timezone
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .communication_service import (
    automation_state,
    dashboard_snapshot,
    ensure_communication_defaults,
    preference_for,
    process_due_messages,
    repayment_obligations,
    run_enabled_rules,
    schedule_message,
)
from .db import get_db
from .dependencies import current_user, require_csrf, require_permissions
from .email_service import provider_status
from .config import get_settings
from .models import CommunicationAutomationState, CommunicationPreference, CommunicationRule, CommunicationScheduledMessage, CommunicationSpecialDay, CommunicationTemplate, User


router = APIRouter(prefix="/api/v1")


class CommunicationPreferenceIn(BaseModel):
    email_enabled: bool = True
    sms_enabled: bool = False
    whatsapp_enabled: bool = False
    in_app_enabled: bool = True
    whatsapp_number: str | None = Field(default=None, max_length=32)
    whatsapp_uses_primary_phone: bool = False
    quiet_hours_start: str | None = Field(default=None, max_length=5)
    quiet_hours_end: str | None = Field(default=None, max_length=5)
    timezone: str = Field(default="Africa/Lagos", max_length=64)


class CommunicationRuleIn(BaseModel):
    enabled: bool = False
    days_offset: int = Field(default=3, ge=0, le=365)
    repeat_interval_days: int = Field(default=1, ge=1, le=365)
    send_time: str = Field(default="08:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    timezone: str = Field(default="Africa/Lagos", max_length=64)
    channels: list[str] = Field(default_factory=lambda: ["in_app", "email"], min_length=1)
    live_outbound_enabled: bool = False


class CommunicationTemplateIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    subject: str = Field(default="", max_length=255)
    body: str = Field(min_length=1, max_length=10000)


class CommunicationSendIn(BaseModel):
    user_id: int
    subject: str = Field(min_length=2, max_length=255)
    body: str = Field(min_length=1, max_length=10000)
    channels: list[str] = Field(default_factory=lambda: ["in_app"], min_length=1)
    scheduled_at: datetime | None = None


class CommunicationAutomationIn(BaseModel):
    automation_enabled: bool | None = None
    emergency_paused: bool | None = None


class SpecialDayIn(BaseModel):
    code: str = Field(min_length=2, max_length=120)
    name: str = Field(min_length=2, max_length=160)
    occasion_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    send_time: str = Field(default="08:00", pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    timezone: str = Field(default="Africa/Lagos", max_length=64)
    template_code: str = "special-day-greeting"
    channels: list[str] = Field(default_factory=lambda: ["in_app", "email"], min_length=1)
    recurrence: str = Field(default="annual", pattern=r"^(annual|once)$")
    enabled: bool = False


def _preference_payload(preference: CommunicationPreference) -> dict[str, Any]:
    return {"id": preference.id, "email_enabled": preference.email_enabled, "sms_enabled": preference.sms_enabled, "whatsapp_enabled": preference.whatsapp_enabled, "in_app_enabled": preference.in_app_enabled, "whatsapp_number": preference.whatsapp_number, "whatsapp_uses_primary_phone": preference.whatsapp_uses_primary_phone, "quiet_hours_start": preference.quiet_hours_start, "quiet_hours_end": preference.quiet_hours_end, "timezone": preference.timezone, "transactional_consent_at": preference.transactional_consent_at, "updated_at": preference.updated_at}


@router.get("/customer/communication/preferences")
def customer_communication_preferences(user: User = Depends(current_user), db: Session = Depends(get_db)):
    preference = preference_for(db, user.id)
    db.commit()
    return _preference_payload(preference)


@router.patch("/customer/communication/preferences")
def update_customer_communication_preferences(payload: CommunicationPreferenceIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, user = auth
    preference = preference_for(db, user.id)
    if payload.whatsapp_enabled and not (payload.whatsapp_number or payload.whatsapp_uses_primary_phone or user.phone):
        raise HTTPException(status_code=422, detail="Provide a WhatsApp number or opt to use the primary phone number")
    for field, value in payload.model_dump().items():
        setattr(preference, field, value)
    preference.updated_at = datetime.now(timezone.utc)
    db.commit()
    return _preference_payload(preference)


@router.get("/admin/communication/dashboard")
def admin_communication_dashboard(_: User = Depends(require_permissions("communication.dashboard.view")), db: Session = Depends(get_db)):
    ensure_communication_defaults(db)
    snapshot = dashboard_snapshot(db)
    snapshot["automation"]["providers"] = provider_status(db, get_settings())
    return snapshot


@router.get("/admin/communication/automation")
def admin_communication_automation(_: User = Depends(require_permissions("communication.dashboard.view")), db: Session = Depends(get_db)):
    ensure_communication_defaults(db)
    state = automation_state(db)
    return {"automation_enabled": state.automation_enabled, "emergency_paused": state.emergency_paused, "timezone": state.timezone, "worker_id": state.worker_id, "last_heartbeat_at": state.last_heartbeat_at, "last_successful_evaluation_at": state.last_successful_evaluation_at, "last_job_processed_at": state.last_job_processed_at, "next_evaluation_at": state.next_evaluation_at, "last_error": state.last_error}


@router.patch("/admin/communication/automation")
def update_communication_automation(payload: CommunicationAutomationIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    from .dependencies import has_permission
    if not has_permission(db, actor, "communication.rules.manage"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    state = automation_state(db)
    values = payload.model_dump(exclude_none=True)
    for field, value in values.items():
        setattr(state, field, value)
    state.updated_by_id = actor.id
    state.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"automation_enabled": state.automation_enabled, "emergency_paused": state.emergency_paused, "updated_at": state.updated_at}


@router.get("/admin/communication/repayments/upcoming")
def admin_upcoming_repayments(_: User = Depends(require_permissions("communication.repayments.view")), db: Session = Depends(get_db)):
    return [item for item in repayment_obligations(db) if item["status"] == "upcoming"]


@router.get("/admin/communication/repayments/overdue")
def admin_overdue_repayments(_: User = Depends(require_permissions("communication.repayments.view")), db: Session = Depends(get_db)):
    return [item for item in repayment_obligations(db) if item["status"] == "overdue"]


@router.get("/admin/communication/rules")
def admin_communication_rules(_: User = Depends(require_permissions("communication.rules.view")), db: Session = Depends(get_db)):
    ensure_communication_defaults(db)
    return [{"id": item.id, "code": item.code, "name": item.name, "description": item.description, "kind": item.kind, "enabled": item.enabled, "days_offset": item.days_offset, "repeat_interval_days": item.repeat_interval_days, "send_time": item.send_time, "timezone": item.timezone, "channels": json.loads(item.channels_json or "[]"), "template_code": item.template_code, "live_outbound_enabled": item.live_outbound_enabled, "updated_at": item.updated_at} for item in db.scalars(select(CommunicationRule).order_by(CommunicationRule.id)).all()]


@router.get("/admin/communication/special-days")
def admin_special_days(_: User = Depends(require_permissions("communication.rules.view")), db: Session = Depends(get_db)):
    return [{"id": item.id, "code": item.code, "name": item.name, "occasion_date": item.occasion_date, "send_time": item.send_time, "timezone": item.timezone, "template_code": item.template_code, "channels": json.loads(item.channels_json or "[]"), "recurrence": item.recurrence, "enabled": item.enabled, "updated_at": item.updated_at} for item in db.scalars(select(CommunicationSpecialDay).order_by(CommunicationSpecialDay.occasion_date)).all()]


@router.post("/admin/communication/special-days")
def create_special_day(payload: SpecialDayIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    from .dependencies import has_permission
    if not has_permission(db, actor, "communication.rules.manage"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    if set(payload.channels) - {"in_app", "email", "sms", "whatsapp"}:
        raise HTTPException(status_code=422, detail="Unsupported communication channel")
    if db.scalar(select(CommunicationSpecialDay.id).where(CommunicationSpecialDay.code == payload.code)):
        raise HTTPException(status_code=409, detail="Special day code already exists")
    item = CommunicationSpecialDay(**payload.model_dump(exclude={"channels"}), channels_json=json.dumps(payload.channels), updated_by_id=actor.id, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc))
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "code": item.code, "enabled": item.enabled}


@router.patch("/admin/communication/special-days/{special_day_id}")
def update_special_day(special_day_id: int, payload: SpecialDayIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    from .dependencies import has_permission
    if not has_permission(db, actor, "communication.rules.manage"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    if set(payload.channels) - {"in_app", "email", "sms", "whatsapp"}:
        raise HTTPException(status_code=422, detail="Unsupported communication channel")
    item = db.get(CommunicationSpecialDay, special_day_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Special day not found")
    for field, value in payload.model_dump(exclude={"channels"}).items():
        setattr(item, field, value)
    item.channels_json = json.dumps(payload.channels)
    item.updated_by_id = actor.id
    item.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": item.id, "code": item.code, "enabled": item.enabled}


@router.patch("/admin/communication/rules/{rule_id}")
def update_communication_rule(rule_id: int, payload: CommunicationRuleIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    from .dependencies import has_permission
    if not has_permission(db, actor, "communication.rules.manage"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    rule = db.get(CommunicationRule, rule_id)
    if rule is None:
        raise HTTPException(status_code=404, detail="Communication rule not found")
    unknown = set(payload.channels) - {"in_app", "email", "sms", "whatsapp"}
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unsupported channel: {sorted(unknown)[0]}")
    for field, value in payload.model_dump().items():
        setattr(rule, "channels_json" if field == "channels" else field, json.dumps(value) if field == "channels" else value)
    rule.updated_by_id = actor.id
    rule.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": rule.id, "enabled": rule.enabled, "channels": json.loads(rule.channels_json), "send_time": rule.send_time, "days_offset": rule.days_offset, "live_outbound_enabled": rule.live_outbound_enabled}


@router.get("/admin/communication/templates")
def admin_communication_templates(_: User = Depends(require_permissions("communication.templates.view")), db: Session = Depends(get_db)):
    ensure_communication_defaults(db)
    return [{"id": item.id, "code": item.code, "name": item.name, "category": item.category, "channel": item.channel, "subject": item.subject, "body": item.body, "status": item.status, "version": item.version, "allowed_variables": json.loads(item.allowed_variables_json or "[]"), "updated_at": item.updated_at} for item in db.scalars(select(CommunicationTemplate).order_by(CommunicationTemplate.name)).all()]


@router.patch("/admin/communication/templates/{template_id}")
def update_communication_template(template_id: int, payload: CommunicationTemplateIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    from .dependencies import has_permission
    if not has_permission(db, actor, "communication.templates.manage"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    template = db.get(CommunicationTemplate, template_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Communication template not found")
    template.name, template.subject, template.body = payload.name, payload.subject, payload.body
    template.version += 1
    template.status = "draft"
    template.updated_by_id = actor.id
    template.updated_at = datetime.now(timezone.utc)
    from .models import CommunicationTemplateVersion
    db.add(CommunicationTemplateVersion(template_id=template.id, version=template.version, subject=template.subject, body=template.body, status="draft", changed_by_id=actor.id))
    db.commit()
    return {"id": template.id, "code": template.code, "status": template.status, "version": template.version}


@router.post("/admin/communication/templates/{template_id}/publish")
def publish_communication_template(template_id: int, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    from .dependencies import has_permission
    if not has_permission(db, actor, "communication.templates.publish"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    template = db.get(CommunicationTemplate, template_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Communication template not found")
    template.status = "published"
    template.updated_by_id = actor.id
    template.updated_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": template.id, "status": template.status, "version": template.version}


@router.get("/admin/communication/providers")
def admin_communication_providers(_: User = Depends(require_permissions("communication.providers.view")), db: Session = Depends(get_db)):
    settings = get_settings()
    return {"email": provider_status(db, settings), "sms": {"status": "unconfigured"}, "whatsapp": {"status": "unconfigured"}}


@router.post("/admin/communication/send")
def admin_send_communication(payload: CommunicationSendIn, auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    from .dependencies import has_permission
    if not has_permission(db, actor, "communication.send"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    user = db.get(User, payload.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=404, detail="Recipient not found")
    unknown = set(payload.channels) - {"in_app", "email", "sms", "whatsapp"}
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unsupported channel: {sorted(unknown)[0]}")
    message = schedule_message(db, user=user, subject=payload.subject, body=payload.body, channels=payload.channels, scheduled_at=payload.scheduled_at, actor_id=actor.id)
    db.commit()
    return {"id": message.id, "status": message.status, "scheduled_at": message.scheduled_at}


@router.get("/admin/communication/history")
def admin_communication_history(_: User = Depends(require_permissions("communication.history.view")), db: Session = Depends(get_db), limit: int = 100):
    rows = db.scalars(select(CommunicationScheduledMessage).order_by(CommunicationScheduledMessage.created_at.desc()).limit(min(limit, 500))).all()
    return [{"id": item.id, "user_id": item.user_id, "category": item.category, "subject": item.subject, "channels": json.loads(item.channels_json or "[]"), "status": item.status, "attempts": item.attempts, "last_error": item.last_error, "scheduled_at": item.scheduled_at, "sent_at": item.sent_at, "created_at": item.created_at} for item in rows]


@router.get("/admin/communication/reports")
def admin_communication_reports(_: User = Depends(require_permissions("communication.reports.view")), db: Session = Depends(get_db)):
    rows = db.scalars(select(CommunicationScheduledMessage)).all()
    return {"total": len(rows), "scheduled": sum(item.status == "scheduled" for item in rows), "queued": sum(item.status == "queued" for item in rows), "failed": sum(item.status == "failed" for item in rows), "sent": sum(item.status == "sent" for item in rows)}


@router.post("/admin/communication/worker/run-once")
def admin_run_communication_worker(auth=Depends(require_csrf), db: Session = Depends(get_db)):
    _, actor = auth
    from .dependencies import has_permission
    if not has_permission(db, actor, "communication.worker.run"):
        raise HTTPException(status_code=403, detail="Insufficient permission")
    # Kept only for explicitly authorised diagnostics. Normal operation is
    # performed by the supervised communication worker process.
    return {"processed": process_due_messages(db), "rules_created": run_enabled_rules(db)}
