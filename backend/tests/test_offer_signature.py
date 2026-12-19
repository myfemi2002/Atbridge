from datetime import datetime, timezone
from uuid import uuid4

import pymupdf
from fastapi.testclient import TestClient

from app.main import app
from app.security import hash_password
from app.db import SessionLocal
from app.models import OfferLetterTemplate, OfferLetterTemplateVersion, User
from app.offer_letter_templates import content_hash, html_to_text, sanitize_html


def csrf(client: TestClient) -> str:
    return client.cookies.get("atbridge_csrf") or ""


def logout(client: TestClient) -> None:
    response = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf(client)})
    assert response.status_code == 204


def test_customer_can_sign_offer_and_receive_accepted_document():
    suffix = uuid4().hex[:8]
    password = "Offer-Signature-Atbridge-2026!"
    customer_email = f"signed-customer-{suffix}@example.com"
    staff_email = f"signed-approver-{suffix}@example.com"
    accountant_email = f"signed-accountant-{suffix}@example.com"
    with SessionLocal() as db:
        db.add_all([
            User(email=staff_email, password_hash=hash_password(password), first_name="Approval", last_name="Officer", role="approving_officer"),
            User(email=accountant_email, password_hash=hash_password(password), first_name="Finance", last_name="Accountant", role="accountant"),
        ])
        db.commit()

    with TestClient(app) as client:
        customer = client.post("/api/v1/auth/register", json={"first_name": "Ada", "last_name": "Customer", "email": customer_email, "password": password, "phone": "08000000001", "terms_accepted": True})
        assert customer.status_code == 201
        product = client.get("/api/v1/loan-products").json()[0]
        custom_html = "<h1>ATBRIDGE CUSTOM OFFER</h1><p>Customer: {{customer_full_name}}</p><p>Issued marker: custom-template-integrity</p>"
        with SessionLocal() as db:
            existing = db.query(OfferLetterTemplate).filter(OfferLetterTemplate.assigned_product_id == product["id"], OfferLetterTemplate.status == "published").all()
            for item in existing:
                item.status = "archived"
            template = OfferLetterTemplate(name=f"Custom integrity {suffix}", assigned_product_id=product["id"], status="published")
            db.add(template)
            db.flush()
            safe_html = sanitize_html(custom_html)
            db.add(OfferLetterTemplateVersion(template_id=template.id, version=1, content_html=safe_html, content_text=html_to_text(safe_html), content_hash=content_hash(safe_html), status="published", published_at=datetime.now(timezone.utc)))
            db.commit()
        application = client.post("/api/v1/loan-applications", headers={"X-CSRF-Token": csrf(client)}, json={"product_id": product["id"], "amount": "100000", "term_months": product["term_months"]})
        assert application.status_code == 201
        application_id = application.json()["id"]
        logout(client)

        assert client.post("/api/v1/auth/staff/login", json={"email": staff_email, "password": password}).status_code == 200
        forwarded = client.post(f"/api/v1/admin/loan-applications/{application_id}/submit-for-approval", headers={"X-CSRF-Token": csrf(client)}, json={"reason": "Offer signature integration test"})
        assert forwarded.status_code == 200
        approved = client.post(f"/api/v1/admin/loan-applications/{application_id}/approve", headers={"X-CSRF-Token": csrf(client)}, json={"reason": "Offer signature integration test"})
        assert approved.status_code == 200
        offer = approved.json()
        logout(client)

        assert client.post("/api/v1/auth/login", json={"email": customer_email, "password": password}).status_code == 200
        signed = client.post(f"/api/v1/loan-applications/{application_id}/accept-offer", headers={"X-CSRF-Token": csrf(client)}, json={"offer_version": offer["version"], "document_sha256": offer["document_sha256"], "signature_method": "typed", "typed_signature": "Ada Customer", "declaration_accepted": True, "acceptance_declaration": "I confirm that I have read and understood the terms and conditions of this loan offer and accept the stated obligations."})
        assert signed.status_code == 200
        assert signed.json()["status"] == "accepted"
        assert signed.json()["acceptance_reference"]
        assert signed.json()["accepted_document_available"] is True
        original = client.get(f"/api/v1/customer/loan-applications/{application_id}/offer/document")
        accepted = client.get(f"/api/v1/customer/loan-applications/{application_id}/offer/accepted-document")
        assert original.status_code == 200 and original.headers["content-type"].startswith("application/pdf")
        assert accepted.status_code == 200 and accepted.headers["content-type"].startswith("application/pdf")
        accepted_text = "".join(page.get_text() for page in pymupdf.open(stream=accepted.content, filetype="pdf"))
        assert "ATBRIDGE CUSTOM OFFER" in accepted_text
        assert "custom-template-integrity" in accepted_text
        assert "Ada Customer" in accepted_text
        duplicate = client.post(f"/api/v1/loan-applications/{application_id}/accept-offer", headers={"X-CSRF-Token": csrf(client)}, json={"offer_version": offer["version"], "document_sha256": offer["document_sha256"], "signature_method": "typed", "typed_signature": "Ada Customer", "declaration_accepted": True, "acceptance_declaration": "I confirm that I have read and understood the terms and conditions of this loan offer and accept the stated obligations."})
        assert duplicate.status_code == 409
