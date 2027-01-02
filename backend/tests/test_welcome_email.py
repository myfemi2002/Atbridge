import json

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import Base
from app.email_service import EmailMessage, queue_email
from app.email_templates import registration_welcome_email


def make_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def test_registration_welcome_email_has_support_link_and_no_contact_email():
    settings = Settings(database_url="sqlite:///:memory:", allow_sqlite_smoke=True, email_public_base_url="http://localhost:5173")
    subject, html, text = registration_welcome_email(settings, "Ade")

    assert subject == "Welcome to Atbridge Loan"
    assert "Hi Ade," in html and "Hi Ade," in text
    assert "Need assistance?" in html and "Need assistance?" in text
    assert "Log in to your Atbridge account and visit the Help & Support section." in text
    assert "http://localhost:5173/customer/support" in html
    assert "http://localhost:5173/customer/support" in text
    assert "http://localhost:5173/dashboard" in html
    assert "/brand/atbridge-logo-horizontal.webp" in html
    assert "Atbridgetech@gmail.com" not in html
    assert "Atbridgetech@gmail.com" not in text


def test_welcome_reply_to_survives_outbox_persistence():
    db = make_db()
    message = EmailMessage("person@example.com", "Ade", "Welcome", "<p>Welcome</p>", "Welcome", "account-created:1", reply_to="reply@example.test")
    delivery = queue_email(db, message)

    assert delivery is not None
    metadata = json.loads(delivery.metadata_json)
    assert metadata["reply_to"] == "reply@example.test"
