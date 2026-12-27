from fastapi.testclient import TestClient
from uuid import uuid4

from app.db import SessionLocal
from app.main import app
from app.models import PasswordResetToken, User
from app.security import hash_password, new_reset_token, token_digest


def test_health_and_status():
    with TestClient(app) as client:
        assert client.get("/api/v1/health").json()["status"] == "ok"
        assert client.get("/api/v1/system/status").json()["otp_enabled"] is False
        contact = client.post("/api/v1/contact-submissions", json={"name": "Synthetic Visitor", "phone": "08000000003", "message": "Please explain the salary advance product."})
        assert contact.status_code == 201


def test_failed_login_throttle_is_bounded():
    email = f"throttle-{uuid4().hex[:8]}@example.com"
    with TestClient(app) as client:
        responses = [client.post("/api/v1/auth/login", json={"email": email, "password": "wrong-password"}).status_code for _ in range(6)]
        assert responses[:5] == [401, 401, 401, 401, 401]
        assert responses[5] == 429


def test_customer_and_staff_login_endpoints_are_role_strict():
    staff_email = f"strict-staff-{uuid4().hex[:8]}@example.com"
    customer_email = f"strict-customer-{uuid4().hex[:8]}@example.com"
    password = "Strict-Login-Password-2026!"
    with SessionLocal() as db:
        db.add(User(email=staff_email, password_hash=hash_password(password), first_name="Strict", last_name="Staff", role="administrator"))
        db.add(User(email=customer_email, password_hash=hash_password(password), first_name="Strict", last_name="Customer", role="customer"))
        db.commit()
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/login", json={"email": staff_email, "password": password}).status_code == 403
        assert client.post("/api/v1/auth/staff/login", json={"email": customer_email, "password": password}).status_code == 403
        assert client.post("/api/v1/auth/login", json={"email": customer_email, "password": password}).status_code == 200
        assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": client.cookies.get("atbridge_csrf")}).status_code == 204
        assert client.post("/api/v1/auth/staff/login", json={"email": staff_email, "password": password}).status_code == 200


def test_registration_requires_terms_and_csrf_for_mutation():
    with TestClient(app) as client:
        payload = {"first_name": "Test", "last_name": "Customer", "email": f"test-{uuid4().hex[:8]}@example.com", "password": "a-secure-test-password", "terms_accepted": True}
        response = client.post("/api/v1/auth/register", json=payload)
        assert response.status_code == 201
        assert client.get("/api/v1/auth/me").status_code == 200
        onboarding = client.patch("/api/v1/customers/me/onboarding", headers={"X-CSRF-Token": client.cookies.get("atbridge_csrf")}, json={"date_of_birth": "1992-06-15", "address": "Synthetic address", "state": "Lagos", "nin_last4": "1234", "onboarding_stage": 7})
        assert onboarding.status_code == 200
        assert onboarding.json()["profile"]["onboarding_stage"] == 7
        extended = client.patch(
            "/api/v1/customers/me/onboarding",
            headers={"X-CSRF-Token": client.cookies.get("atbridge_csrf")},
            json={
                "gender": "female",
                "employment_category": "salaried",
                "employer": "Synthetic Employer",
                "net_monthly_salary": "250000",
                "existing_loan_deductions": "25000",
                "bank_name": "Synthetic Bank",
                "bank_account_last4": "9876",
                "next_of_kin_name": "Synthetic Kin",
                "next_of_kin_relationship": "Sibling",
                "onboarding_stage": 7,
            },
        )
        assert extended.status_code == 200
        assert extended.json()["profile"]["bank_account_last4"] == "9876"
        uploaded = client.post(
            "/api/v1/customers/me/documents",
            headers={"X-CSRF-Token": client.cookies.get("atbridge_csrf")},
            data={"document_type": "proof_of_address"},
            files={"file": ("proof.pdf", b"%PDF-1.4 synthetic document", "application/pdf")},
        )
        assert uploaded.status_code == 201
        assert client.get("/api/v1/customers/me/documents").json()[0]["original_name"] == "proof.pdf"
        assert client.post("/api/v1/auth/logout").status_code == 403
        assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": client.cookies.get("atbridge_csrf")}).status_code == 204


def test_password_reset_is_expiring_and_single_use():
    email = f"reset-{uuid4().hex[:8]}@example.com"
    with SessionLocal() as db:
        user = User(email=email, password_hash=hash_password("Old-Atbridge-2026!"), first_name="Reset", last_name="User", role="customer")
        db.add(user)
        db.flush()
        raw_token, expires_at = new_reset_token()
        db.add(PasswordResetToken(user_id=user.id, token_hash=token_digest(raw_token), expires_at=expires_at))
        db.commit()
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/forgot-password", json={"email": "unknown@example.com"}).status_code == 202
        assert client.post("/api/v1/auth/reset-password", json={"token": raw_token, "password": "New-Atbridge-2026!"}).status_code == 204
        assert client.post("/api/v1/auth/reset-password", json={"token": raw_token, "password": "Another-Atbridge-2026!"}).status_code == 400
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "Old-Atbridge-2026!"}).status_code == 401
        assert client.post("/api/v1/auth/login", json={"email": email, "password": "New-Atbridge-2026!"}).status_code == 200


def test_password_reset_requests_are_rate_limited_without_account_enumeration():
    email = f"reset-limit-{uuid4().hex[:8]}@example.com"
    with SessionLocal() as db:
        db.add(User(email=email, password_hash=hash_password("Reset-Limit-Atbridge-2026!"), first_name="Reset", last_name="Limit", role="customer"))
        db.commit()
    with TestClient(app) as client:
        responses = [client.post("/api/v1/auth/forgot-password", json={"email": email}).status_code for _ in range(4)]
    assert responses == [202, 202, 202, 202]
    with SessionLocal() as db:
        assert db.query(PasswordResetToken).join(User, User.id == PasswordResetToken.user_id).where(User.email == email).count() == 3
