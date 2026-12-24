from decimal import Decimal
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import JournalEntry, JournalLine, Loan, Module, User
from app.security import hash_password


def csrf(client: TestClient) -> str:
    return client.cookies.get("atbridge_csrf") or ""


def logout(client: TestClient) -> None:
    response = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf(client)})
    assert response.status_code == 204


def test_lending_lifecycle_is_scoped_idempotent_and_balanced():
    suffix = uuid4().hex[:8]
    customer_email = f"customer-{suffix}@example.com"
    initiator_email = f"officer-{suffix}@example.com"
    approver_email = f"approver-{suffix}@example.com"
    accountant_email = f"accountant-{suffix}@example.com"
    administrator_email = f"administrator-{suffix}@example.com"
    password = "Lifecycle-Atbridge-2026!"
    with SessionLocal() as db:
        db.add_all([
            User(email=initiator_email, password_hash=hash_password(password), first_name="Loan", last_name="Officer", role="approving_officer"),
            User(email=approver_email, password_hash=hash_password(password), first_name="Approving", last_name="Officer", role="approving_officer"),
            User(email=accountant_email, password_hash=hash_password(password), first_name="Finance", last_name="Accountant", role="accountant"),
            User(email=administrator_email, password_hash=hash_password(password), first_name="System", last_name="Administrator", role="administrator"),
        ])
        db.commit()
        interest_module = db.scalar(select(Module).where(Module.module_key == "interest-adjustments"))
        interest_module.admin_enabled = True
        interest_module.customer_enabled = True
        db.commit()

    with TestClient(app) as client:
        registered = client.post("/api/v1/auth/register", json={"first_name": "Ada", "last_name": "Customer", "email": customer_email, "password": password, "phone": "08000000001", "terms_accepted": True})
        assert registered.status_code == 201
        product = client.get("/api/v1/loan-products").json()[0]
        application = client.post("/api/v1/loan-applications", headers={"X-CSRF-Token": csrf(client)}, json={"product_id": product["id"], "amount": "100000", "term_months": product["term_months"]})
        assert application.status_code == 201
        application_id = application.json()["id"]
        logout(client)

        assert client.post("/api/v1/auth/staff/login", json={"email": initiator_email, "password": password}).status_code in {200, 201}
        submitted = client.post(f"/api/v1/admin/loan-applications/{application_id}/submit-for-approval", headers={"X-CSRF-Token": csrf(client)}, json={"reason": "Income and employment review completed"})
        assert submitted.status_code == 200
        assert submitted.json()["status"] == "pending_approval"
        approval_queue = client.get("/api/v1/admin/loan-approvals")
        assert approval_queue.status_code == 200
        assert any(item["id"] == application_id for item in approval_queue.json())
        queued_item = next(item for item in approval_queue.json() if item["id"] == application_id)
        assert queued_item["applicant"]["id"] == registered.json()["id"]
        assert queued_item["applicant"]["email"] == customer_email
        assert queued_item["loan_product_name"] == product["name"]
        duplicate_forward = client.post(f"/api/v1/admin/loan-applications/{application_id}/submit-for-approval", headers={"X-CSRF-Token": csrf(client)}, json={"reason": "Repeated forwarding request"})
        assert duplicate_forward.status_code == 200
        assert duplicate_forward.json()["status"] == "pending_approval"
        adjustment = client.post(
            f"/api/v1/admin/loan-applications/{application_id}/interest-adjustment",
            headers={"X-CSRF-Token": csrf(client)},
            json={"proposed_rate": "7", "reason": "Customer affordability review"},
        )
        assert adjustment.status_code == 200
        retired_adjustment_approval = client.post(
            f"/api/v1/admin/loan-applications/{application_id}/approve-interest-adjustment",
            headers={"X-CSRF-Token": csrf(client)},
            json={"reason": "No separate approval is required"},
        )
        assert retired_adjustment_approval.status_code == 410
        approved = client.post(f"/api/v1/admin/loan-applications/{application_id}/approve", headers={"X-CSRF-Token": csrf(client)}, json={"reason": "Approval completed by authorized officer"})
        assert approved.status_code == 200
        offer = approved.json()
        approval_queue_after_decision = client.get("/api/v1/admin/loan-approvals")
        assert approval_queue_after_decision.status_code == 200
        assert any(item["id"] == application_id and item["status"] == "approved" for item in approval_queue_after_decision.json())
        assert Decimal(offer["total_repayable"]) > Decimal(offer["principal"])
        assert Decimal(offer["interest_amount"]) < Decimal("10000.00")
        logout(client)

        assert client.post("/api/v1/auth/login", json={"email": customer_email, "password": password}).status_code == 200
        accepted = client.post(f"/api/v1/loan-applications/{application_id}/accept-offer", headers={"X-CSRF-Token": csrf(client)})
        assert accepted.status_code == 200
        logout(client)

        assert client.post("/api/v1/auth/staff/login", json={"email": accountant_email, "password": password}).status_code == 200
        disbursed = client.post(f"/api/v1/admin/loan-applications/{application_id}/disburse", headers={"X-CSRF-Token": csrf(client)}, json={"idempotency_key": f"disburse-{suffix}"})
        assert disbursed.status_code == 201
        loan_id = disbursed.json()["id"]
        assert len(disbursed.json()["installments"]) == product["term_months"]
        repayment_dashboard = client.get("/api/v1/admin/repayments/dashboard")
        assert repayment_dashboard.status_code == 200
        assert Decimal(repayment_dashboard.json()["principal_outstanding"]) >= Decimal("100000.00")
        repayment_search = client.get("/api/v1/admin/repayments/loans/search", params={"q": customer_email})
        assert repayment_search.status_code == 200
        assert any(item["loan_id"] == loan_id for item in repayment_search.json())
        logout(client)
        assert client.post("/api/v1/auth/staff/login", json={"email": administrator_email, "password": password}).status_code == 200
        admin_repayment = client.post(
            "/api/v1/admin/repayments",
            headers={"X-CSRF-Token": csrf(client)},
            json={
                "loan_id": loan_id,
                "amount": "1000",
                "payment_method": "cash",
                "payment_date": "2026-12-20",
                "transaction_reference": f"cash-{suffix}",
                "narration": "Cash collection test",
                "idempotency_key": f"admin-repay-{suffix}",
            },
        )
        assert admin_repayment.status_code == 201
        assert admin_repayment.json()["status"] == "confirmed"
        reversal = client.post(
            f"/api/v1/admin/repayments/{admin_repayment.json()['id']}/reverse",
            headers={"X-CSRF-Token": csrf(client)},
            json={"reason": "Test reversal before customer repayment"},
        )
        assert reversal.status_code == 200
        assert reversal.json()["status"] == "reversed"
        logout(client)

        assert client.post("/api/v1/auth/login", json={"email": customer_email, "password": password}).status_code == 200
        repayment_body = {"amount": "10000", "idempotency_key": f"repay-{suffix}"}
        repayment = client.post(f"/api/v1/loans/{loan_id}/repayments", headers={"X-CSRF-Token": csrf(client)}, json=repayment_body)
        assert repayment.status_code == 201
        duplicate = client.post(f"/api/v1/loans/{loan_id}/repayments", headers={"X-CSRF-Token": csrf(client)}, json=repayment_body)
        assert duplicate.status_code == 201
        assert duplicate.json()["id"] == repayment.json()["id"]
        statement = client.get(f"/api/v1/loans/{loan_id}/statement")
        assert statement.status_code == 200
        assert len(statement.json()["entries"]) == 2

        with SessionLocal() as db:
            loan = db.get(Loan, loan_id)
            assert loan is not None
            assert loan.principal_outstanding + loan.interest_outstanding < loan.total_repayable
            for entry in db.scalars(select(JournalEntry)).all():
                lines = list(db.scalars(select(JournalLine).where(JournalLine.journal_entry_id == entry.id)))
                assert sum((line.debit for line in lines), Decimal("0")) == sum((line.credit for line in lines), Decimal("0"))

        logout(client)
        assert client.post("/api/v1/auth/staff/login", json={"email": initiator_email, "password": password}).status_code == 200
        adjustment = client.post(
            f"/api/v1/loans/{loan_id}/interest-adjustments",
            headers={"X-CSRF-Token": csrf(client)},
            json={
                "proposed_rate": "25",
                "effective_date": "2026-12-10",
                "reason": "Approved repayment-performance repricing",
                "idempotency_key": f"adjust-{suffix}",
            },
        )
        assert adjustment.status_code == 201
        adjustment_id = adjustment.json()["id"]
        self_adjustment_approval = client.post(
            f"/api/v1/admin/interest-adjustments/{adjustment_id}/approve",
            headers={"X-CSRF-Token": csrf(client)},
            json={"reason": "Attempted self approval"},
        )
        assert self_adjustment_approval.status_code == 409
        logout(client)

        assert client.post("/api/v1/auth/staff/login", json={"email": approver_email, "password": password}).status_code == 200
        approved_adjustment = client.post(
            f"/api/v1/admin/interest-adjustments/{adjustment_id}/approve",
            headers={"X-CSRF-Token": csrf(client)},
            json={"reason": "Independent repricing approval"},
        )
        assert approved_adjustment.status_code == 200
        assert approved_adjustment.json()["status"] == "approved"
        logout(client)

        assert client.post("/api/v1/auth/staff/login", json={"email": accountant_email, "password": password}).status_code == 200
        applied_adjustment = client.post(
            f"/api/v1/admin/interest-adjustments/{adjustment_id}/apply",
            headers={"X-CSRF-Token": csrf(client)},
        )
        assert applied_adjustment.status_code == 200
        assert applied_adjustment.json()["status"] == "applied"
        with SessionLocal() as db:
            adjusted_loan = db.get(Loan, loan_id)
            assert adjusted_loan is not None
            assert adjusted_loan.schedule_version == 2
            assert adjusted_loan.interest_amount == Decimal("25000.00")
            interest_module = db.scalar(select(Module).where(Module.module_key == "interest-adjustments"))
            interest_module.admin_enabled = False
            interest_module.customer_enabled = False
            db.commit()
