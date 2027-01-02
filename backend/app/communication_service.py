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
import socket
import uuid
import calendar
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import and_, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .config import get_settings
from .email_service import EmailMessage, queue_email
from .models import (
    CommunicationMessage,
    CommunicationAutomationState,
    CommunicationPreference,
    CommunicationRule,
    CommunicationRuleRun,
    CommunicationScheduledMessage,
    CommunicationSpecialDay,
    CommunicationTemplate,
    CommunicationTemplateVersion,
    CustomerProfile,
    Loan,
    LoanInstallment,
    Notification,
    Repayment,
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
    {
        "code": "special-day-greeting",
        "name": "Special-day greeting",
        "category": "special_day",
        "channel": "email",
        "subject": "Warm wishes from Atbridge",
        "body": "Hello {{first_name}}, warm wishes from everyone at Atbridge on {{occasion_name}}.",
        "variables": ["first_name", "occasion_name"],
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


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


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
        db.add(CommunicationRule(code="repayment-due-soon", name="Upcoming repayment reminders", description="Daily reminder from three days before a scheduled repayment while an amount remains outstanding.", kind="repayment_reminder", enabled=True, days_offset=3, repeat_interval_days=1, send_time="08:00", timezone="Africa/Lagos", channels_json='["in_app","email"]', template_code="repayment-reminder", max_per_obligation=1, live_outbound_enabled=False, created_at=now, updated_at=now))
    elif not default_rule.enabled and default_rule.updated_by_id is None:
        default_rule.enabled = True
    elif default_rule.updated_by_id is None and not default_rule.enabled:
        default_rule.enabled = True
        default_rule.updated_at = now
    overdue_rule = db.scalar(select(CommunicationRule).where(CommunicationRule.code == "repayment-overdue-daily"))
    if overdue_rule is None:
        db.add(CommunicationRule(code="repayment-overdue-daily", name="Overdue repayment reminders", description="Daily overdue reminder subject to customer preferences and contact-frequency safeguards.", kind="repayment_reminder", enabled=True, days_offset=0, repeat_interval_days=1, send_time="08:00", timezone="Africa/Lagos", channels_json='["in_app","email"]', template_code="repayment-overdue", max_per_obligation=1, overdue_aging_days=1, live_outbound_enabled=False, created_at=now, updated_at=now))
    elif not overdue_rule.enabled and overdue_rule.updated_by_id is None:
        overdue_rule.enabled = True
    elif overdue_rule.updated_by_id is None and not overdue_rule.enabled:
        overdue_rule.enabled = True
        overdue_rule.updated_at = now
    if db.scalar(select(CommunicationRule).where(CommunicationRule.code == "repayment-due-today")) is None:
        db.add(CommunicationRule(code="repayment-due-today", name="Due-today repayment reminders", description="Automatic reminder on the scheduled repayment date when the obligation remains outstanding.", kind="repayment_reminder", enabled=True, days_offset=0, repeat_interval_days=1, send_time="08:00", timezone="Africa/Lagos", channels_json='["in_app","email"]', template_code="repayment-reminder", max_per_obligation=1, live_outbound_enabled=False, created_at=now, updated_at=now))
    if db.scalar(select(CommunicationRule).where(CommunicationRule.code == "birthday-greetings")) is None:
        db.add(CommunicationRule(code="birthday-greetings", name="Birthday greetings", description="Daily assessment of customer birthdays with one greeting per customer per year.", kind="birthday", enabled=True, days_offset=0, repeat_interval_days=365, send_time="08:00", timezone="Africa/Lagos", channels_json='["in_app"]', template_code="birthday-greeting", max_per_obligation=1, live_outbound_enabled=False, created_at=now, updated_at=now))
    else:
        birthday_rule = db.scalar(select(CommunicationRule).where(CommunicationRule.code == "birthday-greetings"))
        if birthday_rule and birthday_rule.updated_by_id is None and not birthday_rule.enabled:
            birthday_rule.enabled = True
            birthday_rule.channels_json = '["in_app"]'
            birthday_rule.updated_at = now
    if db.scalar(select(CommunicationRule).where(CommunicationRule.code == "special-day-greetings")) is None:
        db.add(CommunicationRule(code="special-day-greetings", name="Special-day greetings", description="Dispatches only administrator-approved occasions.", kind="special_day", enabled=False, days_offset=0, repeat_interval_days=365, send_time="08:00", timezone="Africa/Lagos", channels_json='["in_app"]', template_code="special-day-greeting", max_per_obligation=1, live_outbound_enabled=False, created_at=now, updated_at=now))
    if db.scalar(select(CommunicationAutomationState).where(CommunicationAutomationState.id == 1)) is None:
        db.add(CommunicationAutomationState(id=1, automation_enabled=True, emergency_paused=False, timezone="Africa/Lagos", created_at=now, updated_at=now))
    db.commit()


def automation_state(db: Session) -> CommunicationAutomationState:
    state = db.get(CommunicationAutomationState, 1)
    if state is None:
        state = CommunicationAutomationState(id=1, automation_enabled=True, emergency_paused=False, timezone="Africa/Lagos", created_at=utcnow(), updated_at=utcnow())
        db.add(state)
        db.flush()
    return state


def acquire_worker_lease(db: Session, worker_id: str, *, lease_seconds: int = 90) -> bool:
    """Claim the singleton scheduler/worker lease without creating per-web-worker schedulers."""
    now = utcnow()
    state = automation_state(db)
    lease_until = _aware(state.lease_until)
    if state.worker_id not in (None, worker_id) and lease_until and lease_until > now:
        db.rollback()
        return False
    result = db.execute(update(CommunicationAutomationState).where(CommunicationAutomationState.id == 1, or_(CommunicationAutomationState.worker_id.is_(None), CommunicationAutomationState.worker_id == worker_id, CommunicationAutomationState.lease_until.is_(None), CommunicationAutomationState.lease_until <= now)).values(worker_id=worker_id, lease_until=now + timedelta(seconds=lease_seconds), last_heartbeat_at=now, started_at=state.started_at or now, updated_at=now))
    db.commit()
    return result.rowcount == 1


def heartbeat(db: Session, worker_id: str, *, error: str | None = None, next_evaluation_at: datetime | None = None) -> None:
    now = utcnow()
    state = automation_state(db)
    if state.worker_id not in (None, worker_id):
        return
    state.worker_id = worker_id
    state.lease_until = now + timedelta(seconds=90)
    state.last_heartbeat_at = now
    state.last_error = error
    if next_evaluation_at is not None:
        state.next_evaluation_at = next_evaluation_at
    state.updated_at = now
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
    today = _now_utc().date()
    state = automation_state(db)
    heartbeat_age = (utcnow() - _aware(state.last_heartbeat_at)).total_seconds() if state.last_heartbeat_at else None
    if not state.automation_enabled or state.emergency_paused:
        service_status = "paused"
    elif heartbeat_age is None or heartbeat_age > 180:
        service_status = "offline"
    elif state.last_error:
        service_status = "degraded"
    else:
        service_status = "running"
    scheduled = list(db.scalars(select(CommunicationScheduledMessage).where(CommunicationScheduledMessage.scheduled_at >= datetime.combine(today, time.min, tzinfo=timezone.utc))).all())
    messages = list(db.scalars(select(CommunicationMessage).where(CommunicationMessage.created_at >= datetime.combine(today, time.min, tzinfo=timezone.utc))).all())
    return {
        "upcoming_count": len(upcoming), "overdue_count": len(overdue),
        "paid_count": sum(item["status"] == "paid" for item in obligations),
        "total_obligations": len(obligations), "upcoming": upcoming[:10], "overdue": overdue[:10],
        "categories": {
            "within_7_days": sum(item["status"] == "upcoming" and 0 <= item["days_until_due"] <= 7 for item in obligations),
            "within_3_days": sum(item["status"] == "upcoming" and 0 <= item["days_until_due"] <= 3 for item in obligations),
            "within_2_days": sum(item["status"] == "upcoming" and 0 <= item["days_until_due"] <= 2 for item in obligations),
            "tomorrow": sum(item["status"] == "upcoming" and item["days_until_due"] == 1 for item in obligations),
            "today": sum(item["status"] == "upcoming" and item["days_until_due"] == 0 for item in obligations),
            "overdue": len(overdue), "paid": sum(item["status"] == "paid" for item in obligations),
        },
        "automation": {
            "status": service_status, "automation_enabled": state.automation_enabled,
            "emergency_paused": state.emergency_paused, "scheduler_status": service_status,
            "worker_status": service_status, "worker_id": state.worker_id,
            "last_heartbeat_at": state.last_heartbeat_at, "last_successful_evaluation_at": state.last_successful_evaluation_at,
            "last_job_processed_at": state.last_job_processed_at, "next_evaluation_at": state.next_evaluation_at,
            "pending_job_count": sum(item.status == "scheduled" for item in scheduled),
            "failed_job_count": sum(item.status == "failed" for item in scheduled),
            "messages_sent_today": sum(item.status in {"sent", "delivered", "sandboxed"} for item in messages),
            "messages_delivered_today": sum(item.status == "delivered" for item in messages),
            "messages_suppressed_today": sum(item.status == "suppressed" for item in messages),
            "business_timezone": state.timezone or "Africa/Lagos",
        },
    }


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
    state = automation_state(db)
    if not state.automation_enabled or state.emergency_paused:
        message.status = "suppressed"
        message.last_error = "Outbound communications are paused by an authorised administrator"
        message.updated_at = now
        return message
    preference = preference_for(db, message.user_id)
    user = db.get(User, message.user_id)
    if user is None:
        message.status, message.last_error = "failed", "Recipient account no longer exists"
        return message
    if preference.quiet_hours_start and preference.quiet_hours_end:
        try:
            local_time = now.astimezone(ZoneInfo(preference.timezone or "Africa/Lagos")).time()
            start = time.fromisoformat(preference.quiet_hours_start)
            end = time.fromisoformat(preference.quiet_hours_end)
            in_quiet_hours = (start <= local_time < end) if start <= end else (local_time >= start or local_time < end)
            if in_quiet_hours:
                message.scheduled_at = now + timedelta(minutes=15)
                message.last_error = "Held during recipient quiet hours"
                message.updated_at = now
                return message
        except (ValueError, KeyError):
            # An invalid preference is ignored rather than blocking account
            # notifications; the saved value remains visible for correction.
            pass
    # Re-check the authoritative instalment immediately before dispatch. A
    # queued reminder is suppressed when payment completed after scheduling,
    # and a partial payment updates the message to the remaining balance.
    if message.obligation_key and message.obligation_key.startswith("loan-installment:"):
        try:
            installment_id = int(message.obligation_key.rsplit(":", 1)[1])
        except ValueError:
            installment_id = 0
        installment = db.get(LoanInstallment, installment_id)
        if installment is None:
            message.status, message.last_error = "suppressed", "Repayment obligation no longer exists"
            message.updated_at = now
            return message
        loan = db.get(Loan, installment.loan_id)
        pending_payment = db.scalar(
            select(Repayment.id).where(
                Repayment.loan_id == installment.loan_id,
                Repayment.verification_status.in_(("pending", "pending_verification", "submitted", "under_review")),
                Repayment.status.not_in(("rejected", "reversed")),
            )
        )
        if pending_payment:
            # A submitted payment is not a verified payment. Hold the reminder
            # and re-evaluate after verification instead of telling the customer
            # that no payment was made.
            message.status = "scheduled"
            message.scheduled_at = now + timedelta(minutes=30)
            message.last_error = "Payment submitted and awaiting verification"
            message.updated_at = now
            return message
        obligation = classify_installment(installment, now.date())
        if obligation["status"] == "paid":
            message.status, message.last_error = "suppressed", "Repayment obligation was fully paid before dispatch"
            message.updated_at = now
            return message
        template = _template(db, message.template_code or "")
        if template and loan:
            variables = {"first_name": user.first_name, "loan_reference": loan.reference, "amount_due": format_naira(obligation["amount_due"]), "due_date": _date(obligation["due_date"]).strftime("%d %b %Y"), "days_label": "today" if obligation["days_until_due"] == 0 else f"in {obligation['days_until_due']} days"}
            message.subject = render_template(template.subject, variables, _json(template.allowed_variables_json, []))
            message.body = render_template(template.body, variables, _json(template.allowed_variables_json, []))
            message.variables_json = json.dumps(variables)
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
            rule = db.get(CommunicationRule, message.rule_id) if message.rule_id else None
            if rule and not rule.live_outbound_enabled and get_settings().app_env.lower() in {"production", "prod", "staging"}:
                record.status, record.last_error = "suppressed", "Live email is not authorised for this rule"
                failures.append(record.last_error)
                db.add(record)
                continue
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
    message.status = "queued" if accepted else ("suppressed" if failures and all("disabled" in item or "not authorised" in item for item in failures) else "failed")
    message.sent_at = None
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


def _send_time(send_time: str, timezone_name: str, now: datetime) -> datetime:
    try:
        local_now = now.astimezone(ZoneInfo(timezone_name or "Africa/Lagos"))
        hour, minute = (int(value) for value in send_time.split(":", 1))
        scheduled_local = datetime.combine(local_now.date(), time(hour, minute), tzinfo=local_now.tzinfo)
        return now if scheduled_local <= now else scheduled_local.astimezone(timezone.utc)
    except (ValueError, KeyError):
        return now


def _rule_send_time(rule: CommunicationRule, now: datetime) -> datetime:
    return _send_time(rule.send_time, rule.timezone, now)


def _claim_rule_run(db: Session, rule: CommunicationRule, user_id: int, obligation_key: str, occurrence_key: str, now: datetime) -> bool:
    try:
        with db.begin_nested():
            db.add(CommunicationRuleRun(rule_id=rule.id, user_id=user_id, obligation_key=obligation_key, occurrence_key=occurrence_key, created_at=now))
            db.flush()
        return True
    except IntegrityError:
        return False


def _schedule_birthday_rules(db: Session, rule: CommunicationRule, now: datetime, limit: int) -> int:
    local_today = now.astimezone(ZoneInfo(rule.timezone or "Africa/Lagos")).date()
    created = 0
    users = db.execute(select(User, CustomerProfile).join(CustomerProfile, CustomerProfile.user_id == User.id).where(User.is_active.is_(True), User.role == "customer").limit(limit)).all()
    for user, profile in users:
        if not profile.date_of_birth:
            continue
        try:
            birth_date = _date(profile.date_of_birth)
        except ValueError:
            continue
        is_birthday = (birth_date.month, birth_date.day) == (local_today.month, local_today.day)
        if birth_date.month == 2 and birth_date.day == 29 and not calendar.isleap(local_today.year):
            is_birthday = (local_today.month, local_today.day) == (2, 28)
        if not is_birthday:
            continue
        obligation_key = f"birthday:{local_today.year}"
        if not _claim_rule_run(db, rule, user.id, obligation_key, str(local_today.year), now):
            continue
        template = _template(db, rule.template_code)
        if not template:
            continue
        variables = {"first_name": user.first_name}
        schedule_message(db, user=user, subject=render_template(template.subject, variables, _json(template.allowed_variables_json, [])), body=render_template(template.body, variables, _json(template.allowed_variables_json, [])), channels=_json(rule.channels_json, ["in_app"]), scheduled_at=_rule_send_time(rule, now), category="special_day", template_code=template.code, variables=variables, rule_id=rule.id, obligation_key=obligation_key, idempotency_key=f"{rule.code}:{user.id}:{local_today.year}")
        created += 1
    return created


def _schedule_special_day_rules(db: Session, rule: CommunicationRule, now: datetime, limit: int) -> int:
    """Schedule only occasions explicitly approved by an administrator."""
    created = 0
    customers = db.execute(select(User).where(User.is_active.is_(True), User.role == "customer").limit(limit)).scalars().all()
    for occasion in db.scalars(select(CommunicationSpecialDay).where(CommunicationSpecialDay.enabled.is_(True))).all():
        try:
            configured_date = _date(occasion.occasion_date)
            zone = ZoneInfo(occasion.timezone or rule.timezone or "Africa/Lagos")
            local_today = now.astimezone(zone).date()
        except (ValueError, KeyError):
            continue
        if occasion.recurrence == "annual":
            eligible = (configured_date.month, configured_date.day) == (local_today.month, local_today.day)
            occurrence_key = f"{local_today.year}"
        else:
            eligible = configured_date == local_today
            occurrence_key = configured_date.isoformat()
        if not eligible:
            continue
        template = _template(db, occasion.template_code or rule.template_code)
        if template is None:
            continue
        send_at = _send_time(occasion.send_time, occasion.timezone, now)
        channels = [channel for channel in _json(occasion.channels_json, _json(rule.channels_json, ["in_app"])) if channel in {"in_app", "email", "sms", "whatsapp"}]
        for user in customers:
            obligation_key = f"special-day:{occasion.code}:{user.id}"
            if not _claim_rule_run(db, rule, user.id, obligation_key, occurrence_key, now):
                continue
            variables = {"first_name": user.first_name, "occasion_name": occasion.name}
            schedule_message(
                db,
                user=user,
                subject=render_template(template.subject, variables, _json(template.allowed_variables_json, [])),
                body=render_template(template.body, variables, _json(template.allowed_variables_json, [])),
                channels=channels,
                scheduled_at=send_at,
                category="special_day",
                template_code=template.code,
                variables=variables,
                rule_id=rule.id,
                obligation_key=obligation_key,
                idempotency_key=f"{rule.code}:{occasion.code}:{user.id}:{occurrence_key}",
            )
            created += 1
    return created


def _schedule_special_days(db: Session, now: datetime, limit: int) -> int:
    created = 0
    for occasion in db.scalars(select(CommunicationSpecialDay).where(CommunicationSpecialDay.enabled.is_(True))).all():
        try:
            configured = _date(occasion.occasion_date)
            local_today = now.astimezone(ZoneInfo(occasion.timezone or "Africa/Lagos")).date()
        except (ValueError, KeyError):
            continue
        matches = (configured.month, configured.day) == (local_today.month, local_today.day) if occasion.recurrence == "annual" else configured == local_today
        if not matches:
            continue
        template = _template(db, occasion.template_code)
        if template is None:
            continue
        users = db.scalars(select(User).where(User.is_active.is_(True), User.role == "customer").limit(limit)).all()
        for user in users:
            variables = {"first_name": user.first_name, "occasion_name": occasion.name}
            schedule_message(db, user=user, subject=render_template(template.subject, variables, _json(template.allowed_variables_json, [])), body=render_template(template.body, variables, _json(template.allowed_variables_json, [])), channels=_json(occasion.channels_json, ["in_app"]), scheduled_at=_rule_send_time(CommunicationRule(send_time=occasion.send_time, timezone=occasion.timezone), now), category="special_day", template_code=template.code, variables=variables, obligation_key=f"special-day:{occasion.code}:{local_today.year}", idempotency_key=f"special-day:{occasion.code}:{user.id}:{local_today.year}")
            created += 1
    return created


def run_enabled_rules(db: Session, *, now: datetime | None = None, limit: int = 500) -> int:
    now = now or utcnow()
    created = 0
    state = automation_state(db)
    if not state.automation_enabled or state.emergency_paused:
        return 0
    created += _schedule_special_days(db, now, limit)
    for rule in db.scalars(select(CommunicationRule).where(CommunicationRule.enabled.is_(True))).all():
        if rule.kind == "birthday":
            created += _schedule_birthday_rules(db, rule, now, limit)
            continue
        if rule.kind == "special_day":
            created += _schedule_special_day_rules(db, rule, now, limit)
            continue
        if rule.kind != "repayment_reminder":
            continue
        for obligation in repayment_obligations(db, limit=limit):
            if obligation["status"] == "paid":
                continue
            if rule.code == "repayment-due-soon" and not (obligation["status"] == "upcoming" and 1 <= obligation["days_until_due"] <= rule.days_offset and (rule.repeat_interval_days <= 1 or (rule.days_offset - obligation["days_until_due"]) % rule.repeat_interval_days == 0)):
                continue
            if rule.code == "repayment-due-today" and not (obligation["status"] == "upcoming" and obligation["days_until_due"] == 0):
                continue
            if rule.code == "repayment-overdue-daily" and (obligation["status"] != "overdue" or abs(obligation["days_until_due"]) < (rule.overdue_aging_days or 0) or (rule.repeat_interval_days > 1 and (abs(obligation["days_until_due"]) - (rule.overdue_aging_days or 0)) % rule.repeat_interval_days != 0)):
                continue
            occurrence = now.date().isoformat()
            obligation_key = f"loan-installment:{obligation['installment_id']}"
            if not _claim_rule_run(db, rule, obligation["customer_id"], obligation_key, occurrence, now):
                continue
            message = schedule_repayment_reminder(db, obligation, rule)
            if message is not None:
                message.scheduled_at = _rule_send_time(rule, now)
            created += 1
    state.last_successful_evaluation_at = now
    state.last_error = None
    state.updated_at = now
    db.commit()
    return created
