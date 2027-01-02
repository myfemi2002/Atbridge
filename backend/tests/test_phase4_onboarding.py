from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import get_settings
from app.db import SessionLocal
from app.main import app
from app.models import CustomerDocument, Role, User, UserRole
from app.security import hash_password


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("atbridge_csrf")}


def test_customer_can_save_resume_and_submit_complete_onboarding():
    suffix = uuid4().hex[:10]
    email = f"phase4-{suffix}@example.com"
    password = "Phase4-Atbridge-2026!"
    with TestClient(app) as client:
        registered = client.post("/api/v1/auth/register", json={"first_name": "Ada", "last_name": "Phase", "email": email, "password": password, "phone": f"080{str(uuid4().int)[-8:]}", "terms_accepted": True, "privacy_accepted": True})
        assert registered.status_code == 201
        headers = csrf(client)

        states = client.get("/api/v1/reference/states")
        assert states.status_code == 200 and len(states.json()) == 37
        assert client.get("/api/v1/reference/states/Lagos/local-governments").json()

        personal = client.patch("/api/v1/customer/onboarding/personal", headers=headers, json={"date_of_birth": "1990-01-02", "gender": "Female", "nationality": "Nigerian", "address": "12 Synthetic Street", "state": "Lagos", "local_government": "Ikeja", "city": "Ikeja"})
        assert personal.status_code == 200
        employment = client.patch("/api/v1/customer/onboarding/employment", headers=headers, json={"employment_category": "local_government", "employer": "Lagos LG", "state_of_employment": "Lagos", "local_government_of_employment": "Ikeja", "department": "Works", "staff_id": f"STAFF-{suffix}", "job_designation": "Officer", "employment_date": "2018-01-01", "employment_status": "Permanent"})
        assert employment.status_code == 200
        financial = client.patch("/api/v1/customer/onboarding/financial", headers=headers, json={"gross_monthly_salary": "300000", "net_monthly_salary": "250000", "existing_loan_deductions": "25000", "financial_commitments": "10000", "other_income": "0", "bank_name": "Access Bank", "account_number": "0123456789", "account_holder_name": "Ada Phase", "salary_account": True})
        assert financial.status_code == 200
        identity = client.patch("/api/v1/customer/onboarding/identity", headers=headers, json={"nin": str(uuid4().int)[-11:], "identity_type": "National ID", "identity_number": "A-12345"})
        assert identity.status_code == 200
        capture_session = client.post("/api/v1/customer/identity/capture-session", headers=headers, data={"document_type": "government_id", "document_side": "front"})
        assert capture_session.status_code == 200
        captured = client.post("/api/v1/customer/identity/capture", headers=headers, data={"session_token": capture_session.json()["session_token"]}, files={"file": ("government-id.jpg", b"\xff\xd8\xff synthetic", "image/jpeg")})
        assert captured.status_code == 201
        assert captured.json()["submission_source"] == "CUSTOMER_CAMERA"
        rejected_identity_upload = client.post("/api/v1/customers/me/documents", headers=headers, data={"document_type": "government_id"}, files={"file": ("government-id.pdf", b"%PDF-1.4 synthetic", "application/pdf")})
        assert rejected_identity_upload.status_code == 403
        for document_type in ("proof_of_address", "staff_id", "payslip"):
            uploaded = client.post("/api/v1/customers/me/documents", headers=headers, data={"document_type": document_type}, files={"file": (f"{document_type}.pdf", b"%PDF-1.4 synthetic", "application/pdf")})
            assert uploaded.status_code == 201
        kin = client.post("/api/v1/customer/onboarding/next-of-kin", headers=headers, json={"full_name": "Grace Phase", "relationship": "Sibling", "phone": "08000000009", "address": "13 Synthetic Street"})
        assert kin.status_code == 200

        draft = client.patch("/api/v1/customer/onboarding/draft", headers=headers, json={"step": 6, "data": {"kin_full_name": "Grace Phase"}})
        assert draft.status_code == 200
        client.post("/api/v1/auth/logout", headers=headers)
        assert client.post("/api/v1/auth/login", json={"email": email, "password": password}).status_code == 200
        resumed = client.get("/api/v1/customer/onboarding")
        assert resumed.status_code == 200
        assert resumed.json()["user"]["profile"]["customer_reference"].startswith("ATB-CUS-")

        submitted = client.post("/api/v1/customer/onboarding/submit", headers=csrf(client), json={"accuracy_accepted": True, "privacy_acknowledged": True, "verification_authorized": True, "credit_check_authorized": False})
        assert submitted.status_code == 200
        assert submitted.json()["progress"]["completion_percent"] == 100
        assert submitted.json()["user"]["profile"]["kyc_status"] == "pending"


def test_customer_dashboard_returns_database_backed_empty_financial_state():
    suffix = uuid4().hex[:10]
    email = f"dashboard-{suffix}@example.com"
    with TestClient(app) as client:
        registered = client.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Dashboard",
                "last_name": "Customer",
                "email": email,
                "password": "Dashboard-Atbridge-2026!",
                "phone": f"080{str(uuid4().int)[-8:]}",
                "terms_accepted": True,
                "privacy_accepted": True,
            },
        )
        assert registered.status_code == 201

        dashboard = client.get("/api/v1/customers/me/dashboard")
        assert dashboard.status_code == 200
        payload = dashboard.json()
        assert payload["user"]["email"] == email
        assert payload["account_balance"] is None
        assert payload["total_savings"] in {"0", "0.00"}
        assert payload["total_thrift"] in {"0", "0.00"}
        assert 0 <= payload["onboarding"]["completion_percent"] <= 100
        assert payload["applications"] == []
        assert payload["loans"] == []
        assert payload["transactions"] == []


def test_customer_document_preview_uses_database_copy_when_file_is_missing():
    suffix = uuid4().hex[:10]
    email = f"document-preview-{suffix}@example.com"
    password = "DocumentPreview-Atbridge-2026!"
    content = b"\x89PNG\r\n\x1a\nsynthetic"
    with TestClient(app) as client:
        registered = client.post("/api/v1/auth/register", json={"first_name": "Preview", "last_name": "Customer", "email": email, "password": password, "phone": f"080{str(uuid4().int)[-8:]}", "terms_accepted": True, "privacy_accepted": True})
        assert registered.status_code == 201
        uploaded = client.post("/api/v1/customers/me/documents", headers=csrf(client), data={"document_type": "passport_photo"}, files={"file": ("portrait.png", content, "image/png")})
        assert uploaded.status_code == 201
        document_id = uploaded.json()["id"]

        with SessionLocal() as db:
            stored = db.get(CustomerDocument, document_id)
            assert stored is not None and stored.content == content
            storage_path = Path(get_settings().document_storage_path).resolve() / stored.storage_name
            storage_path.unlink()

        preview = client.get(f"/api/v1/customers/me/documents/{document_id}")
        assert preview.status_code == 200
        assert preview.content == content


def test_admin_dashboard_returns_database_aggregates_without_demo_figures():
    suffix = uuid4().hex[:10]
    email = f"admin-dashboard-{suffix}@example.com"
    password = "AdminDashboard-Atbridge-2026!"
    with SessionLocal() as db:
        db.add(User(email=email, password_hash=hash_password(password), first_name="Admin", last_name="Dashboard", role="administrator"))
        db.commit()

    with TestClient(app) as client:
        login = client.post("/api/v1/auth/staff/login", json={"email": email, "password": password})
        assert login.status_code == 200
        dashboard = client.get("/api/v1/admin/dashboard")
        assert dashboard.status_code == 200
        customers = client.get("/api/v1/admin/customers")
        assert customers.status_code == 200
        assert isinstance(customers.json(), list)
        payload = dashboard.json()
        assert isinstance(payload["recent_transactions"], list)
        assert len(payload["recent_transactions"]) <= 10
        assert payload["customers"] >= 1
        assert payload["active_customers"] >= 1
        assert float(payload["total_disbursements"]) >= 0
        assert float(payload["total_repayments"]) >= 0
        assert float(payload["principal_outstanding"]) >= 0


def test_assigned_administrator_role_can_load_customer_directory():
    suffix = uuid4().hex[:10]
    email = f"assigned-admin-{suffix}@example.com"
    password = "AssignedAdmin-Atbridge-2026!"
    with SessionLocal() as db:
        admin_role = db.scalar(select(Role).where(Role.code == "administrator"))
        assert admin_role is not None
        user = User(email=email, password_hash=hash_password(password), first_name="Assigned", last_name="Admin", role="staff")
        db.add(user)
        db.flush()
        db.add(UserRole(user_id=user.id, role_id=admin_role.id))
        db.commit()

    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": email, "password": password}).status_code == 200
        customers = client.get("/api/v1/admin/customers")
        assert customers.status_code == 200
        assert isinstance(customers.json(), list)


def test_admin_customer_management_detail_edit_status_and_archive_are_protected():
    suffix = uuid4().hex[:10]
    admin_email = f"customer-actions-admin-{suffix}@example.com"
    customer_email = f"customer-actions-{suffix}@example.com"
    password = "CustomerActions-Atbridge-2026!"
    with SessionLocal() as db:
        db.add(User(email=admin_email, password_hash=hash_password(password), first_name="Actions", last_name="Admin", role="administrator"))
        db.commit()

    with TestClient(app) as client:
        registered = client.post("/api/v1/auth/register", json={"first_name": "Action", "last_name": "Customer", "email": customer_email, "password": password, "phone": "08000000011", "terms_accepted": True, "privacy_accepted": True})
        assert registered.status_code == 201
        customer_id = registered.json()["id"]
        assert client.post("/api/v1/auth/logout", headers=csrf(client)).status_code == 204
        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200

        detail = client.get(f"/api/v1/admin/customers/{customer_id}")
        assert detail.status_code == 200
        assert detail.json()["user"]["email"] == customer_email
        assert "summary" in detail.json()
        assert detail.json()["deletion_eligibility"]["archive_allowed"] is True

        update = client.patch(f"/api/v1/admin/customers/{customer_id}", headers=csrf(client), json={"city": "Ikeja", "reason": "Corrected customer address"})
        assert update.status_code == 200
        assert update.json()["profile"]["city"] == "Ikeja"

        suspended = client.post(f"/api/v1/admin/customers/{customer_id}/suspend", headers=csrf(client), json={"is_active": False, "reason": "Account review required"})
        assert suspended.status_code == 200 and suspended.json()["is_active"] is False
        restored = client.post(f"/api/v1/admin/customers/{customer_id}/restore", headers=csrf(client), json={"is_active": True, "reason": "Review completed"})
        assert restored.status_code == 200 and restored.json()["is_active"] is True

        archived = client.request("DELETE", f"/api/v1/admin/customers/{customer_id}", headers=csrf(client), json={"is_active": False, "reason": "Development account archive"})
        assert archived.status_code == 200 and archived.json()["is_active"] is False


def test_admin_product_lifecycle_and_customer_application_draft_workflow():
    suffix = uuid4().hex[:10]
    admin_email = f"product-admin-{suffix}@example.com"
    customer_email = f"product-customer-{suffix}@example.com"
    password = "ProductPhase-Atbridge-2026!"
    with SessionLocal() as db:
        db.add(User(email=admin_email, password_hash=hash_password(password), first_name="Product", last_name="Admin", role="administrator"))
        db.commit()

    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200
        product = client.post(
            "/api/v1/admin/loan-products",
            headers=csrf(client),
            json={
                "name": f"Phase Product {suffix}",
                "slug": f"phase-product-{suffix}",
                "description": "Test product",
                "min_amount": "50000",
                "max_amount": "500000",
                "annual_rate": "24",
                "term_months": 6,
                "repayment_frequency": "monthly",
                "interest_method": "flat",
                "is_published": False,
                "configuration": {"rate_period": "annual", "min_term_months": 3, "max_term_months": 12, "repayment_frequencies": ["monthly"]},
            },
        )
        assert product.status_code == 201
        product_id = product.json()["id"]
        assert client.post(f"/api/v1/admin/loan-products/{product_id}/publish", headers=csrf(client), json={}).status_code == 200
        assert client.post(f"/api/v1/admin/loan-products/{product_id}/activate", headers=csrf(client), json={}).status_code == 200
        assert client.post(f"/api/v1/admin/loan-products/{product_id}/activate", headers=csrf(client), json={}).status_code == 409
        assert client.get(f"/api/v1/admin/loan-products/{product_id}/applications").status_code == 200
        versions = client.get(f"/api/v1/admin/loan-products/{product_id}/versions")
        assert versions.status_code == 200 and len(versions.json()) >= 3
        assert client.post("/api/v1/auth/logout", headers=csrf(client)).status_code == 204

        registered = client.post("/api/v1/auth/register", json={"first_name": "Draft", "last_name": "Customer", "email": customer_email, "password": password, "phone": "08000000012", "terms_accepted": True, "privacy_accepted": True})
        assert registered.status_code == 201
        draft = client.post("/api/v1/customer/loan-applications/drafts", headers=csrf(client), json={"product_id": product_id, "data": {"amount": "100000", "term_months": 6, "purpose": "Testing"}})
        assert draft.status_code == 201
        submitted = client.post(f"/api/v1/customer/loan-applications/drafts/{draft.json()['id']}/submit", headers=csrf(client), json={})
        assert submitted.status_code == 201
        assert submitted.json()["reference"].startswith("ATB-LA-")
        notifications = client.get("/api/v1/customer/notifications")
        assert notifications.status_code == 200 and any(item["event_key"].startswith("application.submitted:") for item in notifications.json())


def test_staff_departments_roles_and_permissions_are_protected():
    suffix = uuid4().hex[:10]
    admin_email = f"access-admin-{suffix}@example.com"
    password = "AccessPhase-Atbridge-2026!"
    with SessionLocal() as db:
        db.add(User(email=admin_email, password_hash=hash_password(password), first_name="Access", last_name="Admin", role="super_admin"))
        db.commit()

    with TestClient(app) as client:
        login = client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password})
        assert login.status_code == 200
        assert login.json()["is_super_admin"] is True
        assert "*" in login.json()["permissions"]
        permissions = client.get("/api/v1/admin/permissions")
        assert permissions.status_code == 200 and any(item["code"] == "loan_products.publish" for item in permissions.json())
        assert client.get("/api/v1/admin/loan-approvals").status_code == 200
        department = client.post("/api/v1/admin/departments", headers=csrf(client), json={"name": f"Phase Department {suffix}", "description": "Test"})
        assert department.status_code == 201
        roles = client.get("/api/v1/admin/roles")
        assert roles.status_code == 200 and any(item["code"] == "super_admin" for item in roles.json())
