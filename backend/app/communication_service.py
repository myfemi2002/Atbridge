"""Shared communication orchestration for in-app, email, SMS and WhatsApp.

Only email has a configured provider stack today. SMS and WhatsApp remain explicit
not-configured channels until a provider and consent policy are supplied. This
module owns scheduling, suppression, preference checks and reminder classification;
it never changes loan or repayment amounts.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
import hashlib
import json
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import get_settings
from .email_service import EmailMessage, queue_email
from .models import (
    CommunicationMessage,
    CommunicationPreference,
    CommunicationRule,
    CommunicationRuleRun,
    CommunicationScheduledMessage,
    CommunicationTemplate,
    CommunicationTemplateVersion,
    Loan,
    LoanInstallment,
    Notification,
    User,
    utcnow,
)


DEFAULT_TEMPLATES = (
    {
        "code": "repayment-reminder",
        "name": "Repayment reminder",
        "category": "transactional",
        "channel": "email",
        "subject": "Repayment reminder for {{loan_reference}}",
        "body": "Hello {{first_name}}, your repayment of {{amount_due}} for {{loan_reference}} is due on {{due_date}}. Please make your payment through Atbridge.",
        "variables": ["first_name", "loan_reference", "amount_due", "due_date", "days_label"],
    },
    {
        "code": "repayment-overdue",
        "name": "Overdue repayment notice",
        "category": "transactional",
        "channel": "email",
        "subject": "Overdue repayment notice for {{loan_reference}}",
        "body": "Hello {{first_name}}, your repayment of {{amount_due}} for {{loan_reference}} was due on {{due_date}} and remains outstanding. Please contact Atbridge if you need support.",
        "variables": ["first_name", "loan_reference", "amount_due", "due_date", "days_label"],
    },
    {
        "code": "birthday-greeting",
        "name": "Birthday greeting",
        "category": "special_day",
        "channel": "email",
        "subject": "Happy birthday from Atbridge",
        "body": "Hello {{first_name}}, we wish you a wonderful birthday from everyone at Atbridge.",
        "variables": ["first_name"],
    },
)


def _json(value: str | None, default: Any) -> Any:
    try:
        parsed = json.loads(value or "")
        return parsed
    except (TypeError, ValueError):
        return default


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _date(value: str) -> date:
    return date.fromisoformat(value)


def format_naira(value: Decimal | int | float) -> str:
    return f"₦{Decimal(value):,.2f}"


def render_template(value: str, variables: dict[str, Any], allowed: list[str] | None = None) -> str:
    allowed_set = set(allowed or variables.keys())

    def replace(match: re.Match[str]) -> str:
        key = match.group(1).strip()
        if key not in allowed_set:
            return match.group(0)
        return str(variables.get(key, ""))

    return re.sub(r"{{\s*([^{}]+?)\s*}}", replace, value)


def ensure_communication_defaults(db: Session) -> None:
    now = utcnow()
    for definition in DEFAULT_TEMPLATES:
        template = db.scalar(select(CommunicationTemplate).where(CommunicationTemplate.code == definition["code"]))
        if template is None:
            template = CommunicationTemplate(
                code=definition["code"], name=definition["name"], category=definition["category"],
                channel=definition["channel"], subject=definition["subject"], body=definition["body"],
                status="published", version=1, allowed_variables_json=json.dumps(definition["variables"]),
                created_at=now, updated_at=now,
            )
            db.add(template)
            db.flush()
            db.add(CommunicationTemplateVersion(template_id=template.id, version=1, subject=template.subject, body=template.body, status="published", created_at=now))
    default_rule = db.scalar(select(CommunicationRule).where(CommunicationRule.code == "repayment-due-soon"))
    if default_rule is None:
        db.add(CommunicationRule(code="repayment-due-soon", name="Repayment due soon", description="Default reminder three days before a scheduled repayment.", kind="repayment_reminder", enabled=False, days_offset=3, repeat_interval_days=1, send_time="08:00", timezone="Africa/Lagos", channels_json='["in_app","email"]', template_code="repayment-reminder", max_per_obligation=1, live_outbound_enabled=False, created_at=now, updated_at=now))
    overdue_rule = db.scalar(select(CommunicationRule).where(CommunicationRule.code == "repayment-overdue-daily"))
    if overdue_rule is None:
        db.add(CommunicationRule(code="repayment-overdue-daily", name="Overdue repayment follow-up", description="Default daily overdue reminder. Disabled until an authorised operator enables it.", kind="repayment_reminder", enabled=False, days_offset=0, repeat_interval_days=1, send_time="08:00", timezone="Africa/Lagos", channels_json='["in_app","email"]', template_code="repayment-overdue", max_per_obligation=1, overdue_aging_days=1, live_outbound_enabled=False, created_at=now, updated_at=now))
    db.commit()


def preference_for(db: Session, user_id: int) -> CommunicationPreference:
    preference = db.scalar(select(CommunicationPreference).where(CommunicationPreference.user_id == user_id))
    if preference is None:
        preference = CommunicationPreference(user_id=user_id, transactional_consent_at=utcnow(), created_at=utcnow(), updated_at=utcnow())
        db.add(preference)
        db.flush()
    return preference


def _paid_total(installment: LoanInstallment) -> Decimal:
    return sum((Decimal(value or 0) for value in (installment.principal_paid, installment.interest_paid, installment.fee_paid, installment.penalty_paid)), Decimal("0"))


def classify_installment(installment: LoanInstallment, today: date | None = None) -> dict[str, Any]:
    today = today or _now_utc().date()
    due = _date(installment.due_date)
    total = sum((Decimal(value or 0) for value in (installment.principal_due, installment.interest_due, installment.fee_due, installment.penalty_due)), Decimal("0"))
    outstanding = max(Decimal("0"), total - _paid_total(installment))
    if outstanding <= 0:
        status = "paid"
    elif due < today:
        status = "overdue"
    else:
        status = "upcoming"
    return {"installment_id": installment.id, "loan_id": installment.loan_id, "installment_number": installment.installment_number, "due_date": installment.due_date, "amount_due": outstanding, "scheduled_amount": total, "days_until_due": (due - today).days, "status": status}


def repayment_obligations(db: Session, *, user_id: int | None = None, limit: int = 500) -> list[dict[str, Any]]:
    statement = select(LoanInstallment, Loan, User).join(Loan, Loan.id == LoanInstallment.loan_id).join(User, User.id == Loan.customer_id).where(Loan.status.in_(("active", "disbursed", "approved"))).order_by(LoanInstallment.due_date.asc()).limit(limit)
    if user_id is not None:
        statement = statement.where(Loan.customer_id == user_id)
    rows: list[dict[str, Any]] = []
    for installment, loan, user in db.execute(statement).all():
        classification = classify_installment(installment)
        classification.update({"loan_reference": loan.reference, "customer_id": user.id, "customer_name": f"{user.first_name} {user.last_name}".strip(), "customer_email": user.email, "customer_phone": user.phone})
        rows.append(classification)
    return rows


def dashboard_snapshot(db: Session) -> dict[str, Any]:
    obligations = repayment_obligations(db)
    upcoming = [item for item in obligations if item["status"] == "upcoming"]
    overdue = [item for item in obligations if item["status"] == "overdue"]
    return {"upcoming_count": len(upcoming), "overdue_count": len(overdue), "paid_count": sum(item["status"] == "paid" for item in obligations), "total_obligations": len(obligations), "upcoming": upcoming[:10], "overdue": overdue[:10]}


def _template(db: Session, code: str) -> CommunicationTemplate | None:
    return db.scalar(select(CommunicationTemplate).where(CommunicationTemplate.code == code, CommunicationTemplate.status == "published"))


def schedule_message(db: Session, *, user: User, subject: str, body: str, channels: list[str], scheduled_at: datetime | None = None, category: str = "transactional", template_code: str | None = None, variables: dict[str, Any] | None = None, rule_id: int | None = None, actor_id: int | None = None, obligation_key: str | None = None, idempotency_key: str | None = None) -> CommunicationScheduledMessage:
    when = scheduled_at or utcnow()
    key = idempotency_key or hashlib.sha256(f"{category}:{template_code}:{user.id}:{obligation_key or subject}:{when.isoformat()}".encode()).hexdigest()
    existing = db.scalar(select(CommunicationScheduledMessage).where(CommunicationScheduledMessage.idempotency_key == key))
    if existing:
        return existing
    message = CommunicationScheduledMessage(user_id=user.id, category=category, template_code=template_code, subject=subject, body=body, variables_json=json.dumps(variables or {}), channels_json=json.dumps(channels), scheduled_at=when, status="scheduled", idempotency_key=key, rule_id=rule_id, actor_id=actor_id, obligation_key=obligation_key, created_at=utcnow(), updated_at=utcnow())
    db.add(message)
    db.flush()
    return message


def schedule_repayment_reminder(db: Session, obligation: dict[str, Any], rule: CommunicationRule, *, actor_id: int | None = None) -> CommunicationScheduledMessage | None:
    user = db.get(User, obligation["customer_id"])
    if user is None:
        return None
    due = _date(obligation["due_date"])
    variables = {"first_name": user.first_name, "loan_reference": obligation["loan_reference"], "amount_due": format_naira(obligation["amount_due"]), "due_date": due.strftime("%d %b %Y"), "days_label": "today" if obligation["days_until_due"] == 0 else f"in {obligation['days_until_due']} days"}
    template = _template(db, rule.template_code)
    if template is None:
        raise ValueError(f"Published communication template '{rule.template_code}' is unavailable")
    channels = [channel for channel in _json(rule.channels_json, ["in_app"]) if channel in {"in_app", "email", "sms", "whatsapp"}]
    return schedule_message(db, user=user, subject=render_template(template.subject, variables, _json(template.allowed_variables_json, [])), body=render_template(template.body, variables, _json(template.allowed_variables_json, [])), channels=channels, scheduled_at=utcnow(), template_code=template.code, variables=variables, rule_id=rule.id, actor_id=actor_id, obligation_key=f"loan-installment:{obligation['installment_id']}", idempotency_key=f"{rule.code}:{user.id}:{obligation['installment_id']}:{due.isoformat()}:{utcnow().date().isoformat()}")


def process_scheduled_message(db: Session, message: CommunicationScheduledMessage) -> CommunicationScheduledMessage:
    now = utcnow()
    message.attempts += 1
    preference = preference_for(db, message.user_id)
    user = db.get(User, message.user_id)
    if user is None:
        message.status, message.last_error = "failed", "Recipient account no longer exists"
        return message
    channels = _json(message.channels_json, ["in_app"])
    accepted = 0
    failures: list[str] = []
    for channel in channels:
        enabled = {"in_app": preference.in_app_enabled, "email": preference.email_enabled, "sms": preference.sms_enabled, "whatsapp": preference.whatsapp_enabled}.get(channel, False)
        if not enabled:
            failures.append(f"{channel} disabled by recipient preference")
            continue
        record = CommunicationMessage(scheduled_message_id=message.id, user_id=user.id, channel=channel, status="queued", attempts=1, queued_at=now, created_at=now)
        if channel == "in_app":
            existing = db.scalar(select(Notification.id).where(Notification.user_id == user.id, Notification.event_key == f"communication:{message.id}"))
            if not existing:
                db.add(Notification(user_id=user.id, event_key=f"communication:{message.id}", title=message.subject, message=message.body, created_at=now))
            record.status, record.sent_at = "sent", now
            accepted += 1
        elif channel == "email":
            delivery = queue_email(db, EmailMessage(to_email=user.email, to_name=f"{user.first_name} {user.last_name}".strip(), subject=message.subject, html=f"<p>{message.body}</p>", text=message.body, event_key=f"communication:{message.id}", category=message.category), user_id=user.id)
            if delivery is None:
                record.status, record.last_error = "suppressed", "Recipient email is suppressed"
                failures.append(record.last_error)
            else:
                record.status = "queued"
                record.provider_message_id = str(delivery.id)
                accepted += 1
        else:
            record.status, record.last_error = "failed", f"{channel} provider is not configured"
            failures.append(record.last_error)
        db.add(record)
    message.status = "queued" if accepted else "failed"
    message.sent_at = now if accepted else None
    message.last_error = "; ".join(failures)[:500] if failures else None
    message.updated_at = now
    return message


def process_due_messages(db: Session, limit: int = 50) -> int:
    now = utcnow()
    messages = list(db.scalars(select(CommunicationScheduledMessage).where(CommunicationScheduledMessage.status == "scheduled", CommunicationScheduledMessage.scheduled_at <= now).order_by(CommunicationScheduledMessage.scheduled_at.asc()).limit(limit)))
    for message in messages:
        process_scheduled_message(db, message)
    db.commit()
    return len(messages)


def run_enabled_rules(db: Session, *, now: datetime | None = None, limit: int = 500) -> int:
    now = now or utcnow()
    created = 0
    for rule in db.scalars(select(CommunicationRule).where(CommunicationRule.enabled.is_(True), CommunicationRule.kind == "repayment_reminder")).all():
        for obligation in repayment_obligations(db, limit=limit):
            if obligation["status"] == "paid":
                continue
            if rule.code == "repayment-due-soon" and obligation["days_until_due"] != rule.days_offset:
                continue
            if rule.code == "repayment-overdue-daily" and (obligation["status"] != "overdue" or abs(obligation["days_until_due"]) < (rule.overdue_aging_days or 0)):
                continue
            occurrence = now.date().isoformat()
            run = CommunicationRuleRun(rule_id=rule.id, user_id=obligation["customer_id"], obligation_key=f"loan-installment:{obligation['installment_id']}", occurrence_key=occurrence, created_at=now)
            db.add(run)
            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                continue
            schedule_repayment_reminder(db, obligation, rule)
            created += 1
    db.commit()
    return created
