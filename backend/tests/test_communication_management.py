from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.communication_service import acquire_worker_lease, classify_installment, ensure_communication_defaults, process_scheduled_message, repayment_obligations, run_enabled_rules, schedule_message
from app.config import Settings
from app.db import Base
from app.models import CommunicationScheduledMessage, CommunicationSpecialDay, CustomerProfile, Loan, LoanInstallment, Repayment, User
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


def test_communication_defaults_are_enabled_for_automatic_evaluation_but_live_outbound_is_safe():
    db = make_db()
    ensure_communication_defaults(db)
    from app.models import CommunicationRule, CommunicationTemplate
    assert db.scalar(CommunicationTemplate.__table__.select().where(CommunicationTemplate.code == "repayment-reminder")) is not None
    rules = db.query(CommunicationRule).all()
    assert rules
    repayment_rules = [rule for rule in rules if rule.kind == "repayment_reminder"]
    assert repayment_rules and all(rule.enabled for rule in repayment_rules)
    assert all(not rule.live_outbound_enabled for rule in repayment_rules)


def test_enabled_rule_schedules_upcoming_reminder_and_is_idempotent():
    db = make_db()
    user = make_user(db)
    make_loan(db, user, (date.today() + timedelta(days=3)).isoformat())
    ensure_communication_defaults(db)
    now = datetime.now(timezone.utc)
    assert run_enabled_rules(db, now=now) >= 1
    first_count = db.query(CommunicationScheduledMessage).count()
    assert first_count >= 1
    assert run_enabled_rules(db, now=now) == 0
    assert db.query(CommunicationScheduledMessage).count() == first_count


def test_pending_payment_holds_reminder_until_verification():
    db = make_db()
    user = make_user(db)
    installment = make_loan(db, user, (date.today() + timedelta(days=1)).isoformat())
    db.add(Repayment(loan_id=installment.loan_id, reference="RCP-COMM-PENDING", idempotency_key="COMM-PENDING", amount=Decimal("1000"), payment_method="bank_transfer", payment_date=date.today().isoformat(), verification_status="pending_verification", status="pending_verification", recorded_by_id=user.id))
    db.commit()
    message = schedule_message(db, user=user, subject="Reminder", body="Please pay", channels=["in_app"], obligation_key=f"loan-installment:{installment.id}")
    process_scheduled_message(db, message)
    assert message.status == "scheduled"
    assert "awaiting verification" in (message.last_error or "")


def test_birthday_rule_schedules_one_annual_greeting():
    db = make_db()
    user = make_user(db)
    db.add(CustomerProfile(user_id=user.id, date_of_birth=date.today().isoformat()))
    db.commit()
    ensure_communication_defaults(db)
    assert run_enabled_rules(db, now=datetime.now(timezone.utc)) >= 1
    assert db.query(CommunicationScheduledMessage).filter(CommunicationScheduledMessage.category == "special_day").count() == 1


def test_queued_reminder_is_suppressed_when_authoritative_installment_is_paid():
    db = make_db()
    user = make_user(db)
    installment = make_loan(db, user, date.today().isoformat())
    message = schedule_message(db, user=user, subject="Reminder", body="Please pay", channels=["in_app"], obligation_key=f"loan-installment:{installment.id}", template_code="repayment-reminder", idempotency_key="paid-before-dispatch")
    installment.principal_paid = Decimal("100000")
    installment.interest_paid = Decimal("10000")
    process_scheduled_message(db, message)
    assert message.status == "suppressed"
    assert "fully paid" in (message.last_error or "")


def test_only_one_worker_can_hold_the_automation_lease():
    db = make_db()
    ensure_communication_defaults(db)
    assert acquire_worker_lease(db, "worker-a") is True
    assert acquire_worker_lease(db, "worker-b") is False


def test_approved_special_day_schedules_one_greeting_per_customer_and_year():
    db = make_db()
    user = make_user(db)
    ensure_communication_defaults(db)
    db.add(CommunicationSpecialDay(code="new-year", name="New Year", occasion_date=date.today().isoformat(), template_code="special-day-greeting", channels_json='["in_app"]', recurrence="annual", enabled=True))
    db.commit()
    assert run_enabled_rules(db, now=datetime.now(timezone.utc)) >= 1
    assert db.query(CommunicationScheduledMessage).filter(CommunicationScheduledMessage.obligation_key.like("special-day:%")).count() == 1
