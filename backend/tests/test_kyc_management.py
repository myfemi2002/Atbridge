from uuid import uuid4

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import CustomerProfile, User
from app.security import hash_password


def csrf(client: TestClient) -> str:
    return client.cookies.get("atbridge_csrf") or ""


def test_kyc_endpoints_require_authentication():
    with TestClient(app) as client:
        assert client.get("/api/v1/customer/kyc").status_code == 401
        assert client.get("/api/v1/admin/kyc").status_code == 401
        assert client.get("/api/v1/admin/kyc/summary").status_code == 401
        assert client.get("/api/v1/admin/kyc/reports").status_code == 401


def test_super_admin_can_read_kyc_queue_and_reports():
    suffix = uuid4().hex[:8]
    email = f"kyc-test-admin-{suffix}@example.com"
    password = "Kyc-Atbridge-2026!"
    with SessionLocal() as db:
        db.add(User(email=email, password_hash=hash_password(password), first_name="KYC", last_name="Admin", role="super_admin"))
        db.commit()

    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": email, "password": password}).status_code == 200
        queue = client.get("/api/v1/admin/kyc?limit=10")
        assert queue.status_code == 200
        assert {"items", "total", "summary"}.issubset(queue.json())
        summary = client.get("/api/v1/admin/kyc/summary")
        assert summary.status_code == 200
        assert {"total", "pending", "under_review", "verified", "additional_information", "rejected", "reverification_required"}.issubset(summary.json())
        report = client.get("/api/v1/admin/kyc/reports")
        assert report.status_code == 200
        assert {"summary", "by_category", "by_branch"}.issubset(report.json())
        assert client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf(client)}).status_code == 204


def test_kyc_queue_search_matches_customer_identity_fields_case_insensitively():
    suffix = uuid4().hex[:8]
    admin_email = f"kyc-search-admin-{suffix}@example.com"
    customer_email = f"ada.search-{suffix}@example.com"
    password = "Kyc-Search-2026!"
    with SessionLocal() as db:
        db.add(User(email=admin_email, password_hash=hash_password(password), first_name="Search", last_name="Admin", role="super_admin"))
        customer = User(email=customer_email, password_hash=hash_password(password), first_name="Ada", last_name="Balogun", phone="08012345678", role="customer")
        db.add(customer)
        db.flush()
        db.add(CustomerProfile(user_id=customer.id, customer_reference=f"ATB-SEARCH-{suffix.upper()}", other_names="Ademola", branch="Lagos HQ"))
        db.commit()

    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200
        for term in ("ademola", "ada balogun", customer_email.upper(), "08012345678", f"atb-search-{suffix}"):
            response = client.get("/api/v1/admin/kyc", params={"q": term, "limit": 10})
            assert response.status_code == 200
            assert any(item["customer"]["email"] == customer_email for item in response.json()["items"])
