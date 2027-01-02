import re
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import CustomerProfile, EmailDelivery, User
from app.security import hash_password


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("atbridge_csrf") or ""}


def test_admin_assisted_customer_uses_activation_and_camera_provenance():
    suffix = uuid4().hex[:8]
    admin_email = f"assisted-admin-{suffix}@example.com"
    customer_email = f"assisted-customer-{suffix}@example.com"
    password = "Assisted-Atbridge-2027!"
    with SessionLocal() as db:
        db.add(User(email=admin_email, password_hash=hash_password(password), first_name="Assisted", last_name="Admin", role="administrator"))
        db.commit()

    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200
        created = client.post("/api/v1/admin/customers", headers=csrf(client), json={"first_name": "New", "last_name": "Customer", "email": customer_email, "phone": f"080{str(uuid4().int)[-8:]}", "branch": "Lagos HQ", "employment_category": "business", "customer_authorization": True})
        assert created.status_code == 201
        customer_id = created.json()["id"]
        with SessionLocal() as db:
            profile = db.scalar(select(CustomerProfile).where(CustomerProfile.user_id == customer_id))
            delivery = db.scalar(select(EmailDelivery).where(EmailDelivery.event_key == f"customer-activation:{customer_id}"))
            assert profile and profile.registration_source == "ADMIN_ASSISTED" and profile.created_by_admin_id is not None
            assert delivery and "/activate?token=" in delivery.html_body
            token = re.search(r"/activate\?token=([^\"&]+)", delivery.html_body).group(1)

        reset = client.post("/api/v1/auth/reset-password", json={"token": token, "password": "Customer-Activated-2027!"})
        assert reset.status_code == 204
        assert client.post("/api/v1/auth/login", json={"email": customer_email, "password": "Customer-Activated-2027!"}).status_code == 200
        customer_headers = csrf(client)
        session = client.post("/api/v1/customer/identity/capture-session", headers=customer_headers, data={"document_type": "government_id", "document_side": "front"})
        assert session.status_code == 200
        capture = client.post("/api/v1/customer/identity/capture", headers=customer_headers, data={"session_token": session.json()["session_token"]}, files={"file": ("id.jpg", b"\xff\xd8\xff image", "image/jpeg")})
        assert capture.status_code == 201
        assert capture.json()["submission_source"] == "CUSTOMER_CAMERA"
        assert client.post("/api/v1/customers/me/documents", headers=customer_headers, data={"document_type": "government_id"}, files={"file": ("id.pdf", b"%PDF-1.4 file", "application/pdf")}).status_code == 403

        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200
        admin_headers = csrf(client)
        admin_session = client.post(f"/api/v1/admin/customers/{customer_id}/identity/capture-session", headers=admin_headers, data={"document_type": "government_id", "document_side": "back"})
        assert admin_session.status_code == 200
        admin_capture = client.post(f"/api/v1/admin/customers/{customer_id}/identity/capture", headers=admin_headers, data={"session_token": admin_session.json()["session_token"]}, files={"file": ("admin-id.jpg", b"\xff\xd8\xff admin image", "image/jpeg")})
        assert admin_capture.status_code == 201
        assert admin_capture.json()["submission_source"] == "ADMIN_CAMERA"
        admin_upload = client.post(f"/api/v1/admin/customers/{customer_id}/identity/upload", headers=admin_headers, data={"document_type": "passport", "document_side": "biodata"}, files={"file": ("admin-passport.pdf", b"%PDF-1.4 admin file", "application/pdf")})
        assert admin_upload.status_code == 201
        assert admin_upload.json()["submission_source"] == "ADMIN_FILE_UPLOAD"
