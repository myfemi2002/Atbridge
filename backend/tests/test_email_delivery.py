from datetime import datetime, timezone

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import Base
from app.email_service import EmailMessage, ProviderError, ProviderResult, process_delivery, provider_status, queue_email
from app.models import EmailDelivery, EmailProviderConfig, EmailSuppression


def make_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def make_settings(**values):
    return Settings(database_url="sqlite:///:memory:", allow_sqlite_smoke=True, **values)


def add_provider(db, code, *, enabled=True, primary=False, priority=1):
    row = EmailProviderConfig(provider_code=code, enabled=enabled, is_primary=primary, priority=priority, status="unconfigured")
    db.add(row)
    db.flush()
    return row


def delivery():
    return EmailDelivery(event_key="test-event", recipient_email="person@example.com", subject="Test", html_body="<p>Test</p>", text_body="Test", idempotency_key="test-key")


def test_local_sandbox_never_calls_provider(monkeypatch):
    db = make_db()
    add_provider(db, "brevo", primary=True)
    settings = make_settings(email_local_sandbox=True)
    called = False

    class Never:
        configured = True
        def send(self, *_args):
            nonlocal called
            called = True
            raise AssertionError("provider must not be called in the local sandbox")

    monkeypatch.setattr("app.email_service._adapter", lambda *_args: Never())
    item = delivery()
    process_delivery(db, item, settings)
    assert item.status == "sandboxed"
    assert not called


def test_transient_failure_fails_over_to_enabled_backup(monkeypatch):
    db = make_db()
    add_provider(db, "brevo", primary=True, priority=1)
    add_provider(db, "mailtrap", priority=2)
    settings = make_settings(email_local_sandbox=False, brevo_api_key="secret", mailtrap_api_token="secret")

    class Primary:
        configured = True
        def send(self, *_args):
            raise ProviderError("rate limited", retryable=True)

    class Backup:
        configured = True
        def send(self, *_args):
            return ProviderResult("backup-message")

    monkeypatch.setattr("app.email_service._adapter", lambda code, _settings: Primary() if code == "brevo" else Backup())
    item = delivery()
    process_delivery(db, item, settings)
    assert item.status == "sent"
    assert item.provider_code == "mailtrap"
    assert item.provider_message_id == "backup-message"


def test_ambiguous_timeout_does_not_fail_over(monkeypatch):
    db = make_db()
    add_provider(db, "brevo", primary=True, priority=1)
    add_provider(db, "mailtrap", priority=2)
    settings = make_settings(email_local_sandbox=False, brevo_api_key="secret", mailtrap_api_token="secret")
    called = []

    class Adapter:
        configured = True
        def __init__(self, code): self.code = code
        def send(self, *_args):
            called.append(self.code)
            raise ProviderError("timeout", retryable=True, ambiguous=True)

    monkeypatch.setattr("app.email_service._adapter", lambda code, _settings: Adapter(code))
    item = delivery()
    process_delivery(db, item, settings)
    assert item.status == "needs_reconciliation"
    assert called == ["brevo"]


def test_suppression_is_honoured_and_secrets_are_not_exposed():
    db = make_db()
    db.add(EmailSuppression(email="person@example.com", reason="complaint"))
    db.commit()
    message = EmailMessage("person@example.com", None, "Blocked", "<p>Blocked</p>", "Blocked", "suppressed")
    assert queue_email(db, message) is None
    settings = make_settings(brevo_api_key="do-not-return")
    rows = provider_status(db, settings)
    assert all("do-not-return" not in str(row) for row in rows)
