"""Transactional email outbox and provider adapters.

Provider credentials are read only from server-side settings.  This module deliberately
returns safe provider metadata and never includes a credential in an exception or API
payload.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import Settings, get_settings
from .models import EmailDelivery, EmailProviderConfig, EmailSuppression, EmailWebhookEvent, User, utcnow


PROVIDER_DEFINITIONS = (
    ("brevo", "Brevo", "Proposed primary", 1),
    ("mailtrap", "Mailtrap Email Live Sending", "Proposed backup", 2),
    ("mailjet", "Mailjet", "Proposed backup", 3),
    ("resend", "Resend", "Available backup", 4),
    ("maileroo", "Maileroo", "Available backup", 5),
    ("unitpost", "Unitpost", "Available backup", 6),
)


@dataclass(frozen=True)
class EmailMessage:
    to_email: str
    to_name: str | None
    subject: str
    html: str
    text: str
    event_key: str
    category: str = "transactional"
    reply_to: str | None = None


@dataclass(frozen=True)
class ProviderResult:
    message_id: str | None
    status: str = "accepted"


class ProviderError(Exception):
    def __init__(self, message: str, *, retryable: bool = False, ambiguous: bool = False, permanent: bool = False, configuration: bool = False, status_code: int | None = None):
        super().__init__(message)
        self.retryable = retryable
        self.ambiguous = ambiguous
        self.permanent = permanent
        self.configuration = configuration
        self.status_code = status_code


def safe_error(value: str, limit: int = 500) -> str:
    return " ".join((value or "").replace("\r", " ").replace("\n", " ").split())[:limit] or "Provider request failed"


def _display_from(settings: Settings) -> str:
    return f"{settings.email_from_name} <{settings.email_from_address}>"


class ProviderAdapter:
    code = ""
    name = ""

    def __init__(self, settings: Settings):
        self.settings = settings

    @property
    def configured(self) -> bool:
        return False

    def send(self, message: EmailMessage, idempotency_key: str) -> ProviderResult:
        raise NotImplementedError

    def _request(self, method: str, url: str, *, headers: dict[str, str] | None = None, json_body: dict[str, Any] | None = None, auth: tuple[str, str] | None = None) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=httpx.Timeout(20.0, connect=5.0)) as client:
                response = client.request(method, url, headers=headers, json=json_body, auth=auth)
        except httpx.TimeoutException as exc:
            # The provider may have accepted the message. Never fail over on this path.
            raise ProviderError("Provider request timed out; reconciliation required", retryable=True, ambiguous=True) from exc
        except httpx.ConnectError as exc:
            raise ProviderError("Provider connection could not be established", retryable=True) from exc
        except httpx.HTTPError as exc:
            raise ProviderError("Provider transport error", retryable=True) from exc
        if response.status_code >= 400:
            if response.status_code in {408, 425, 429} or response.status_code >= 500:
                raise ProviderError(f"Provider temporary failure ({response.status_code})", retryable=True, status_code=response.status_code)
            if response.status_code in {401, 403}:
                raise ProviderError(f"Provider authentication/configuration rejected ({response.status_code})", configuration=True, permanent=True, status_code=response.status_code)
            raise ProviderError(f"Provider rejected message ({response.status_code})", permanent=True, status_code=response.status_code)
        try:
            data = response.json()
            return data if isinstance(data, dict) else {}
        except ValueError:
            return {}


class BrevoAdapter(ProviderAdapter):
    code, name = "brevo", "Brevo"

    @property
    def configured(self) -> bool:
        return bool(self.settings.brevo_api_key and self.settings.email_from_address)

    def send(self, message: EmailMessage, idempotency_key: str) -> ProviderResult:
        payload = {"sender": {"name": self.settings.email_from_name, "email": self.settings.email_from_address}, "to": [{"email": message.to_email, **({"name": message.to_name} if message.to_name else {})}], "subject": message.subject, "htmlContent": message.html, "textContent": message.text}
        if message.reply_to:
            payload["replyTo"] = {"email": message.reply_to}
        data = self._request("POST", "https://api.brevo.com/v3/smtp/email", headers={"api-key": self.settings.brevo_api_key, "IdempotencyKey": idempotency_key}, json_body=payload)
        return ProviderResult(str(data.get("messageId") or data.get("message_id") or "") or None)


class MailtrapAdapter(ProviderAdapter):
    code, name = "mailtrap", "Mailtrap Email Live Sending"

    @property
    def configured(self) -> bool:
        return bool(self.settings.mailtrap_api_token and self.settings.email_from_address)

    def send(self, message: EmailMessage, idempotency_key: str) -> ProviderResult:
        payload = {"from": {"email": self.settings.email_from_address, "name": self.settings.email_from_name}, "to": [{"email": message.to_email, **({"name": message.to_name} if message.to_name else {})}], "subject": message.subject, "html": message.html, "text": message.text}
        if message.reply_to:
            payload["headers"] = {"Reply-To": message.reply_to}
        data = self._request("POST", "https://send.api.mailtrap.io/api/send", headers={"Authorization": f"Bearer {self.settings.mailtrap_api_token}", "Idempotency-Key": idempotency_key}, json_body=payload)
        ids = data.get("message_ids") or data.get("messageIds") or []
        return ProviderResult(str(ids[0]) if isinstance(ids, list) and ids else str(data.get("id") or "") or None)


class MailjetAdapter(ProviderAdapter):
    code, name = "mailjet", "Mailjet"

    @property
    def configured(self) -> bool:
        return bool(self.settings.mailjet_api_key and self.settings.mailjet_api_secret and self.settings.email_from_address)

    def send(self, message: EmailMessage, idempotency_key: str) -> ProviderResult:
        item = {"From": {"Email": self.settings.email_from_address, "Name": self.settings.email_from_name}, "To": [{"Email": message.to_email, **({"Name": message.to_name} if message.to_name else {})}], "Subject": message.subject, "HTMLPart": message.html, "TextPart": message.text}
        if message.reply_to:
            item["ReplyTo"] = message.reply_to
        data = self._request("POST", "https://api.mailjet.com/v3.1/send", headers={"X-Atbridge-Idempotency-Key": idempotency_key}, auth=(self.settings.mailjet_api_key, self.settings.mailjet_api_secret), json_body={"Messages": [item]})
        messages = data.get("Messages") or data.get("messages") or []
        first = messages[0] if isinstance(messages, list) and messages else {}
        return ProviderResult(str(first.get("To") or first.get("MessageID") or data.get("id") or "") or None)


class ResendAdapter(ProviderAdapter):
    code, name = "resend", "Resend"

    @property
    def configured(self) -> bool:
        return bool(self.settings.resend_api_key and self.settings.email_from_address)

    def send(self, message: EmailMessage, idempotency_key: str) -> ProviderResult:
        payload = {"from": _display_from(self.settings), "to": [message.to_email], "subject": message.subject, "html": message.html, "text": message.text}
        if message.reply_to:
            payload["reply_to"] = [message.reply_to]
        data = self._request("POST", "https://api.resend.com/emails", headers={"Authorization": f"Bearer {self.settings.resend_api_key}", "Idempotency-Key": idempotency_key}, json_body=payload)
        return ProviderResult(str(data.get("id") or "") or None)


class MailerooAdapter(ProviderAdapter):
    code, name = "maileroo", "Maileroo"

    @property
    def configured(self) -> bool:
        return bool(self.settings.maileroo_api_key and self.settings.email_from_address)

    def send(self, message: EmailMessage, idempotency_key: str) -> ProviderResult:
        payload = {"from": _display_from(self.settings), "to": [message.to_email], "subject": message.subject, "html": message.html, "text": message.text}
        if message.reply_to:
            payload["reply_to"] = message.reply_to
        data = self._request("POST", "https://smtp.maileroo.com/api/v2/emails", headers={"Authorization": f"Bearer {self.settings.maileroo_api_key}", "Idempotency-Key": idempotency_key}, json_body=payload)
        return ProviderResult(str(data.get("id") or data.get("message_id") or "") or None)


class UnitpostAdapter(ProviderAdapter):
    code, name = "unitpost", "Unitpost"

    @property
    def configured(self) -> bool:
        return bool(self.settings.unitpost_api_key and self.settings.email_from_address)

    def send(self, message: EmailMessage, idempotency_key: str) -> ProviderResult:
        payload = {"from": _display_from(self.settings), "to": message.to_email, "subject": message.subject, "html": message.html, "text": message.text}
        if message.reply_to:
            payload["reply_to"] = message.reply_to
        data = self._request("POST", "https://www.unitpost.com/api/v1/email", headers={"Authorization": f"Bearer {self.settings.unitpost_api_key}", "Idempotency-Key": idempotency_key, "User-Agent": "atbridge-loan/1.0"}, json_body=payload)
        return ProviderResult(str(data.get("id") or data.get("message_id") or "") or None)


ADAPTERS = {item.code: item for item in (BrevoAdapter, MailtrapAdapter, MailjetAdapter, ResendAdapter, MailerooAdapter, UnitpostAdapter)}


def ensure_email_provider_rows(db: Session) -> None:
    existing = {item.provider_code: item for item in db.scalars(select(EmailProviderConfig)).all()}
    for code, _name, _role, priority in PROVIDER_DEFINITIONS:
        if code not in existing:
            db.add(EmailProviderConfig(provider_code=code, enabled=False, priority=priority, is_primary=False, status="unconfigured"))
    db.commit()


def _adapter(code: str, settings: Settings) -> ProviderAdapter:
    return ADAPTERS[code](settings)


def _idempotency_key(message: EmailMessage) -> str:
    return hashlib.sha256(f"{message.category}:{message.event_key}:{message.to_email}".encode()).hexdigest()


def queue_email(db: Session, message: EmailMessage, *, user_id: int | None = None) -> EmailDelivery | None:
    email = message.to_email.strip().lower()
    if not email or db.scalar(select(EmailSuppression.id).where(EmailSuppression.email == email)):
        return None
    key = _idempotency_key(message)
    existing = db.scalar(select(EmailDelivery).where(EmailDelivery.idempotency_key == key))
    if existing:
        return existing
    metadata = {"user_id": user_id} if user_id else {}
    if message.reply_to:
        metadata["reply_to"] = message.reply_to
    delivery = EmailDelivery(event_key=message.event_key, recipient_email=email, recipient_name=message.to_name, subject=message.subject, html_body=message.html, text_body=message.text, category=message.category, idempotency_key=key, metadata_json=json.dumps(metadata))
    db.add(delivery)
    return delivery


def _enabled_configs(db: Session) -> list[EmailProviderConfig]:
    return list(db.scalars(select(EmailProviderConfig).where(EmailProviderConfig.enabled.is_(True)).order_by(EmailProviderConfig.is_primary.desc(), EmailProviderConfig.priority.asc(), EmailProviderConfig.id.asc())))


def _sandbox(settings: Settings) -> bool:
    return settings.app_env.lower() in {"development", "dev", "test", "testing"} and settings.email_local_sandbox


def process_delivery(db: Session, delivery: EmailDelivery, settings: Settings | None = None) -> EmailDelivery:
    settings = settings or get_settings()
    now = utcnow()
    delivery.attempts = (delivery.attempts or 0) + 1
    if _sandbox(settings):
        delivery.status = "sandboxed"
        delivery.provider_code = "local_sandbox"
        delivery.sent_at = now
        delivery.last_error = None
        return delivery
    configs = _enabled_configs(db)
    if not configs:
        delivery.status = "failed"
        delivery.last_error = "No enabled email provider is available"
        return delivery
    try:
        metadata = json.loads(delivery.metadata_json or "{}")
    except (TypeError, json.JSONDecodeError):
        metadata = {}
    message = EmailMessage(delivery.recipient_email, delivery.recipient_name, delivery.subject, delivery.html_body, delivery.text_body, delivery.event_key, delivery.category, metadata.get("reply_to"))
    for config in configs:
        adapter = _adapter(config.provider_code, settings)
        config.last_checked_at = now
        if not adapter.configured:
            config.status = "unconfigured"
            config.last_error = "Server-side provider configuration is incomplete"
            delivery.last_error = config.last_error
            continue
        try:
            result = adapter.send(message, delivery.idempotency_key)
            delivery.status = "sent"
            delivery.provider_code = config.provider_code
            delivery.provider_message_id = result.message_id
            delivery.sent_at = now
            delivery.last_error = None
            config.status = "healthy"
            config.last_error = None
            config.last_success_at = now
            return delivery
        except ProviderError as exc:
            error = safe_error(str(exc))
            config.last_error = error
            config.status = "unavailable" if exc.configuration or exc.permanent else "degraded"
            delivery.provider_code = config.provider_code
            delivery.last_error = error
            if exc.ambiguous:
                delivery.status = "needs_reconciliation"
                return delivery
            if not exc.retryable:
                delivery.status = "failed"
                return delivery
    delivery.max_attempts = delivery.max_attempts or 5
    delivery.status = "retryable" if delivery.attempts < delivery.max_attempts else "failed"
    delivery.next_attempt_at = now + timedelta(minutes=min(60, 2 ** min(delivery.attempts, 6))) if delivery.status == "retryable" else None
    return delivery


def send_test_email(db: Session, address: str, actor_id: int, settings: Settings | None = None, provider_code: str | None = None) -> dict[str, Any]:
    settings = settings or get_settings()
    message = EmailMessage(address.strip().lower(), None, "Atbridge transactional email test", "<p>This is a test email from Atbridge Loan.</p>", "This is a test email from Atbridge Loan.", f"admin-test:{actor_id}:{datetime.now(timezone.utc).timestamp()}")
    delivery = EmailDelivery(event_key=message.event_key, recipient_email=message.to_email, subject=message.subject, html_body=message.html, text_body=message.text, category="transactional", idempotency_key=_idempotency_key(message))
    db.add(delivery)
    db.flush()
    if _sandbox(settings):
        process_delivery(db, delivery, settings)
    else:
        configs = {item.provider_code: item for item in db.scalars(select(EmailProviderConfig)).all()}
        selected = provider_code or next((item.provider_code for item in _enabled_configs(db)), None)
        if not selected or selected not in ADAPTERS:
            delivery.status, delivery.last_error = "failed", "Choose a configured provider to test"
        else:
            config = configs.get(selected)
            adapter = _adapter(selected, settings)
            delivery.provider_code = selected
            config.last_checked_at = utcnow() if config else None
            if not adapter.configured:
                delivery.status, delivery.last_error = "failed", "Server-side provider configuration is incomplete"
                if config:
                    config.status, config.last_error = "unconfigured", delivery.last_error
            else:
                try:
                    result = adapter.send(message, delivery.idempotency_key)
                    delivery.status, delivery.provider_message_id, delivery.sent_at = "sent", result.message_id, utcnow()
                    if config:
                        config.status, config.last_error, config.last_success_at = "healthy", None, delivery.sent_at
                except ProviderError as exc:
                    delivery.status, delivery.last_error = ("needs_reconciliation" if exc.ambiguous else "failed"), safe_error(str(exc))
                    if config:
                        config.status, config.last_error = "degraded" if exc.retryable else "unavailable", delivery.last_error
    db.commit()
    return {"status": delivery.status, "provider": delivery.provider_code, "message_id": delivery.provider_message_id, "error": delivery.last_error}


def provider_status(db: Session, settings: Settings | None = None) -> list[dict[str, Any]]:
    settings = settings or get_settings()
    ensure_email_provider_rows(db)
    configs = {item.provider_code: item for item in db.scalars(select(EmailProviderConfig)).all()}
    output: list[dict[str, Any]] = []
    for code, name, role, proposed_priority in PROVIDER_DEFINITIONS:
        config = configs[code]
        adapter = _adapter(code, settings)
        output.append({"code": code, "name": name, "proposed_role": role, "configured": adapter.configured, "enabled": config.enabled, "primary": config.is_primary, "priority": config.priority or proposed_priority, "status": "sandbox" if _sandbox(settings) and config.status == "unconfigured" else config.status, "last_error": config.last_error, "last_success_at": config.last_success_at, "last_checked_at": config.last_checked_at})
    return output


def verify_webhook_signature(provider: str, body: bytes, signature: str | None, settings: Settings) -> bool:
    secret = getattr(settings, f"{provider}_webhook_secret", "")
    if not secret:
        return False
    supplied = (signature or "").replace("sha256=", "", 1)
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return bool(supplied) and hmac.compare_digest(supplied, expected)


def apply_webhook(db: Session, provider: str, payload: dict[str, Any]) -> None:
    event_id = str(payload.get("id") or payload.get("event_id") or payload.get("message_id") or hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest())
    if db.scalar(select(EmailWebhookEvent.id).where(EmailWebhookEvent.external_event_id == event_id)):
        return
    event_type = str(payload.get("type") or payload.get("event") or payload.get("status") or "unknown").lower()
    db.add(EmailWebhookEvent(provider_code=provider, external_event_id=event_id, event_type=event_type))
    message_id = str(payload.get("message_id") or payload.get("messageId") or payload.get("email_id") or payload.get("id") or "")
    delivery = db.scalar(select(EmailDelivery).where(EmailDelivery.provider_message_id == message_id)) if message_id else None
    if not delivery:
        return
    now = utcnow()
    if any(word in event_type for word in ("deliver", "sent")):
        delivery.status, delivery.delivered_at = "delivered", now
    elif any(word in event_type for word in ("bounce", "reject")):
        delivery.status, delivery.bounced_at = "bounced", now
        email = delivery.recipient_email.lower()
        if not db.scalar(select(EmailSuppression.id).where(EmailSuppression.email == email)):
            db.add(EmailSuppression(email=email, reason="bounce"))
    elif any(word in event_type for word in ("complaint", "spam", "unsubscribe")):
        delivery.status, delivery.complained_at = "complained", now
        email = delivery.recipient_email.lower()
        if not db.scalar(select(EmailSuppression.id).where(EmailSuppression.email == email)):
            db.add(EmailSuppression(email=email, reason="complaint"))
