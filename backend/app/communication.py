"""Communication Management API routes."""

from datetime import datetime, timezone
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .communication_service import (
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
from .models import CommunicationPreference, CommunicationRule, CommunicationScheduledMessage, CommunicationTemplate, User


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
    return dashboard_snapshot(db)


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
    return {"processed": process_due_messages(db), "rules_created": run_enabled_rules(db)}
