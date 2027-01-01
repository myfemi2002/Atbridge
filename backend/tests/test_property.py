from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import Disbursement, Loan, LoanApplication, LoanProduct, Module, Property, PropertyFundingAllocation, PropertyPayment, PropertyPurchase, User
from app.security import hash_password


def create_user(role: str) -> tuple[str, str]:
    email = f"property-{role}-{uuid4().hex[:10]}@example.test"
    password = "PropertyTestPassword123!"
    with SessionLocal() as db:
        db.add(User(email=email, password_hash=hash_password(password), first_name="Property", last_name="Tester", role=role))
        db.commit()
    return email, password


def csrf(client: TestClient) -> str:
    response = client.get("/api/v1/auth/csrf")
    return response.headers.get("X-CSRF-Token") or response.json()["csrf_token"]


def test_property_media_validation_and_customer_gallery():
    admin_email, admin_password = create_user("super_admin")
    customer_email, customer_password = create_user("customer")
    with TestClient(app) as admin, TestClient(app) as customer:
        assert admin.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": admin_password}).status_code == 200
        headers = lambda client: {"X-CSRF-Token": csrf(client)}
        created = admin.post("/api/v1/admin/properties", headers=headers(admin), json={"title": "Gallery Gardens", "price": "20000", "category": "residential"})
        assert created.status_code == 201, created.text
        property_id = created.json()["id"]
        invalid = admin.post(f"/api/v1/admin/properties/{property_id}/media/upload", headers=headers(admin), data={"media_type": "image", "category": "front_view"}, files={"file": ("not-an-image.jpg", b"MZ-this-is-not-an-image", "image/jpeg")})
        assert invalid.status_code == 415
        uploaded = admin.post(f"/api/v1/admin/properties/{property_id}/media/upload", headers=headers(admin), data={"media_type": "rotation", "category": "front_view", "is_cover": "true", "title": "Front view"}, files={"file": ("front.jpg", b"\xff\xd8\xff\xe0synthetic-jpeg", "image/jpeg")})
        assert uploaded.status_code == 201, uploaded.text
        media_id = uploaded.json()["id"]
        assert admin.patch(f"/api/v1/admin/property-media/{media_id}", headers=headers(admin), json={"caption": "Front elevation", "alt_text": "Front elevation of the property", "sort_order": 1}).status_code == 200
        assert customer.post("/api/v1/auth/login", json={"email": customer_email, "password": customer_password}).status_code == 200
        assert customer.get(uploaded.json()["url"]).status_code == 404
        assert admin.patch(f"/api/v1/admin/properties/{property_id}/verify", headers=headers(admin), json={}).status_code == 200
        assert admin.patch(f"/api/v1/admin/properties/{property_id}/publish", headers=headers(admin)).status_code == 200
        detail = customer.get(f"/api/v1/customer/properties/{property_id}")
        assert detail.status_code == 200 and detail.json()["media"][0]["caption"] == "Front elevation"


def test_property_create_respects_disabled_module():
    admin_email, admin_password = create_user("super_admin")
    with SessionLocal() as db:
        module = db.scalar(select(Module).where(Module.module_key == "property-financing"))
        module.admin_enabled = False
        db.commit()
    with TestClient(app) as admin:
        assert admin.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": admin_password}).status_code == 200
        response = admin.post("/api/v1/admin/properties", headers={"X-CSRF-Token": csrf(admin)}, json={"title": "Unavailable Gardens", "price": "20000", "category": "residential"})
        assert response.status_code == 409
        assert response.json()["detail"] == "Module is disabled"


def test_property_payment_verification_and_sale_gates():
    admin_email, admin_password = create_user("super_admin")
    customer_email, customer_password = create_user("customer")
    with TestClient(app) as admin, TestClient(app) as customer:
        assert admin.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": admin_password}).status_code == 200
        headers = lambda client: {"X-CSRF-Token": csrf(client)}
        property_response = admin.post("/api/v1/admin/properties", headers=headers(admin), json={"title": "Synthetic Gardens", "price": "10000", "location": "Test City", "category": "residential", "deposit_percent": "20", "duration_months": 2})
        assert property_response.status_code == 201, property_response.text
        property_id = property_response.json()["id"]
        assert admin.patch(f"/api/v1/admin/properties/{property_id}/verify", headers=headers(admin), json={}).status_code == 200
        assert admin.patch(f"/api/v1/admin/properties/{property_id}/publish", headers=headers(admin)).status_code == 200
        assert customer.post("/api/v1/auth/login", json={"email": customer_email, "password": customer_password}).status_code == 200
        application = customer.post(f"/api/v1/customer/properties/{property_id}/applications", headers=headers(customer), json={"purchase_model": "instalment", "initial_deposit": "2000"})
        assert application.status_code == 201, application.text
        applications = admin.get("/api/v1/admin/property-applications")
        application_id = next(item["id"] for item in applications.json() if item["id"] == application.json()["id"])
        approved = admin.patch(f"/api/v1/admin/property-applications/{application_id}/approve", headers=headers(admin))
        assert approved.status_code == 200, approved.text
        purchase_id = approved.json()["id"]
        idempotency_key = f"property-{uuid4().hex}"
        payment = admin.post(f"/api/v1/admin/property-purchases/{purchase_id}/payments", headers=headers(admin), json={"amount": "3000", "payment_method": "transfer", "idempotency_key": idempotency_key, "transaction_reference": f"TX-{uuid4().hex}"})
        assert payment.status_code == 201 and payment.json()["status"] == "pending"
        duplicate = admin.post(f"/api/v1/admin/property-purchases/{purchase_id}/payments", headers=headers(admin), json={"amount": "3000", "payment_method": "transfer", "idempotency_key": idempotency_key, "transaction_reference": f"TX-{uuid4().hex}"})
        assert duplicate.status_code == 409
        payment_id = admin.get("/api/v1/admin/property-payments").json()[0]["id"]
        verified = admin.patch(f"/api/v1/admin/property-payments/{payment_id}/verify", headers=headers(admin))
        assert verified.status_code == 200
        detail = customer.get(f"/api/v1/customer/property-purchases/{purchase_id}").json()
        assert detail["verified_paid"] == "3000.00" and detail["outstanding"] == "7000.00"
        assert admin.post(f"/api/v1/admin/property-purchases/{purchase_id}/finalise", headers=headers(admin)).status_code == 409
        second = admin.post(f"/api/v1/admin/property-purchases/{purchase_id}/payments", headers=headers(admin), json={"amount": "7000", "payment_method": "transfer", "idempotency_key": f"property-{uuid4().hex}", "transaction_reference": f"TX-{uuid4().hex}"})
        assert second.status_code == 201
        second_id = second.json()["id"]
        second_verified = admin.patch(f"/api/v1/admin/property-payments/{second_id}/verify", headers=headers(admin))
        assert second_verified.status_code == 200, second_verified.text
        assert second_verified.json()["status"] == "fully_paid", second_verified.text
        assert customer.get(f"/api/v1/customer/property-payments/{second_id}/receipt").status_code == 200
        document = admin.post(f"/api/v1/admin/property-purchases/{purchase_id}/documents", headers=headers(admin), json={"name": "Purchase Agreement", "document_type": "purchase_agreement"})
        assert document.status_code == 201
        assert admin.patch(f"/api/v1/admin/property-documents/{document.json()['id']}/issue", headers=headers(admin)).status_code == 200
        handover = admin.post(f"/api/v1/admin/property-purchases/{purchase_id}/handover/complete", headers=headers(admin), json={"checklist": {"keys": True}})
        assert handover.status_code == 200, handover.text
        finalised = admin.post(f"/api/v1/admin/property-purchases/{purchase_id}/finalise", headers=headers(admin))
        assert finalised.status_code == 200, finalised.text
        assert all(item["id"] != property_id for item in customer.get("/api/v1/customer/properties").json())
        assert customer.get(f"/api/v1/customer/property-purchases/{purchase_id}").json()["status"] == "completed"


def test_property_statement_separates_financing_funding_from_loan_repayment():
    admin_email, admin_password = create_user("super_admin")
    customer_email, customer_password = create_user("customer")
    with SessionLocal() as db:
        product = db.scalar(select(LoanProduct).where(LoanProduct.slug == "salary-advance"))
        admin = db.scalar(select(User).where(User.email == admin_email))
        customer = db.scalar(select(User).where(User.email == customer_email))
        property_item = Property(reference=f"ATB-PROP-{uuid4().hex[:8].upper()}", title="Financed Gardens", category="residential", status="published", price=30000000, deposit_percent=20, duration_months=12, created_by_id=admin.id)
        db.add(property_item); db.flush()
        loan_application = LoanApplication(reference=f"ATB-LA-{uuid4().hex[:8].upper()}", applicant_id=customer.id, product_id=product.id, purpose="Property financing test", amount=20000000, term_months=12, default_interest_rate=product.annual_rate, status="disbursed")
        db.add(loan_application); db.flush()
        purchase = PropertyPurchase(reference=f"ATB-PUR-{uuid4().hex[:8].upper()}", property_id=property_item.id, customer_id=customer.id, purchase_model="financing", agreed_price=30000000, initial_deposit=10000000, loan_application_id=loan_application.id, status="fully_paid")
        db.add(purchase); db.flush()
        loan = Loan(reference=f"ATL-{uuid4().hex[:8].upper()}", application_id=loan_application.id, customer_id=customer.id, product_id=product.id, principal=20000000, interest_amount=2000000, total_repayable=22000000, principal_outstanding=20000000, interest_outstanding=2000000, term_months=12, repayment_frequency="monthly", status="active")
        db.add(loan); db.flush()
        disbursement = Disbursement(loan_id=loan.id, reference=f"DSB-{uuid4().hex[:8].upper()}", idempotency_key=f"property-test-{uuid4().hex}", amount=20000000, recorded_by_id=admin.id)
        db.add(disbursement); db.flush()
        db.add(PropertyPayment(reference=f"ATB-PPM-{uuid4().hex[:8].upper()}", purchase_id=purchase.id, amount=10000000, payment_method="transfer", transaction_reference=f"TX-{uuid4().hex}", status="verified", recorded_by_id=admin.id, verified_by_id=admin.id, receipt_reference=f"ATB-RCT-{uuid4().hex[:8].upper()}"))
        db.add(PropertyFundingAllocation(purchase_id=purchase.id, loan_id=loan.id, disbursement_id=disbursement.id, amount=20000000, allocated_by_id=admin.id))
        db.commit()
        purchase_id = purchase.id
    with TestClient(app) as customer:
        assert customer.post("/api/v1/auth/login", json={"email": customer_email, "password": customer_password}).status_code == 200
        response = customer.get(f"/api/v1/customer/property-purchases/{purchase_id}/statement")
        assert response.status_code == 200
        import pymupdf as fitz
        document = fitz.open(stream=response.content, filetype="pdf")
        text = "\n".join(page.get_text() for page in document)
        assert "Verified financing funding: NGN 20000000.00" in text
        assert "Outstanding property funding: NGN 0.00" in text
