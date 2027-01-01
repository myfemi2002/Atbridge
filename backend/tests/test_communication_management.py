from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.communication_service import classify_installment, ensure_communication_defaults, process_scheduled_message, repayment_obligations, schedule_message
from app.config import Settings
from app.db import Base
from app.models import Loan, LoanInstallment, User
from app.security import hash_password


def make_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return Session(engine)


def make_user(db: Session) -> User:
    user = User(email="communication@example.test", password_hash=hash_password("CommunicationTestPassword123!"), first_name="Ada", last_name="Tester", phone="+2348000000000", role="customer")
    db.add(user)
    db.flush()
    return user


def make_loan(db: Session, user: User, due_date: str) -> LoanInstallment:
    loan = Loan(reference="ATB-LN-COMM-001", application_id=1, customer_id=user.id, product_id=1, principal=Decimal("100000"), interest_amount=Decimal("10000"), total_repayable=Decimal("110000"), principal_outstanding=Decimal("100000"), interest_outstanding=Decimal("10000"), term_months=1, repayment_frequency="monthly", status="active")
    db.add(loan)
    db.flush()
    installment = LoanInstallment(loan_id=loan.id, installment_number=1, due_date=due_date, principal_due=Decimal("100000"), interest_due=Decimal("10000"), fee_due=Decimal("0"), penalty_due=Decimal("0"))
    db.add(installment)
    db.flush()
    return installment


def test_repayment_classification_uses_outstanding_schedule_amount():
    db = make_db()
    user = make_user(db)
    installment = make_loan(db, user, (date.today() - timedelta(days=2)).isoformat())
    result = classify_installment(installment)
    assert result["status"] == "overdue"
    assert result["amount_due"] == Decimal("110000")
    installment.principal_paid = Decimal("100000")
    installment.interest_paid = Decimal("10000")
    assert classify_installment(installment)["status"] == "paid"


def test_scheduled_message_is_idempotent_and_preferences_are_honoured():
    db = make_db()
    user = make_user(db)
    first = schedule_message(db, user=user, subject="Reminder", body="Please pay", channels=["in_app", "email"], idempotency_key="same-message")
    second = schedule_message(db, user=user, subject="Reminder", body="Please pay", channels=["in_app", "email"], idempotency_key="same-message")
    assert first.id == second.id
    process_scheduled_message(db, first)
    db.commit()
    assert first.status == "queued"
    assert first.last_error is None


def test_communication_defaults_are_disabled_until_an_operator_enables_them():
    db = make_db()
    ensure_communication_defaults(db)
    from app.models import CommunicationRule, CommunicationTemplate
    assert db.scalar(CommunicationTemplate.__table__.select().where(CommunicationTemplate.code == "repayment-reminder")) is not None
    rules = db.query(CommunicationRule).all()
    assert rules and all(not rule.enabled for rule in rules)
