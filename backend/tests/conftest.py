"""Deterministic synthetic data for the isolated regression suite.

The application deliberately does not seed demo loan products or credentials
on startup. These fixtures provide only the baseline records required by tests
that exercise shared lending workflows against a fresh database.
"""

import os
import hashlib
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.db import SessionLocal
from app.models import LoanProduct, Module, OfferLetterTemplate, OfferLetterTemplateProduct, OfferLetterTemplateVersion, User
from app.module_management import seed_modules
from app.security import hash_password


@pytest.fixture(autouse=True)
def isolated_lending_fixtures():
    with SessionLocal() as db:
        seed_modules(db)
        product = db.scalar(select(LoanProduct).where(LoanProduct.slug == "salary-advance"))
        if not product:
            product = LoanProduct(name="Salary Advance", slug="salary-advance", description="Synthetic regression product", min_amount=50000, max_amount=1000000, annual_rate=20, term_months=6, repayment_frequency="monthly", interest_method="flat", is_published=True)
            db.add(product); db.flush()
        if not db.scalar(select(OfferLetterTemplateProduct.id).where(OfferLetterTemplateProduct.product_id == product.id, OfferLetterTemplateProduct.is_default.is_(True))):
            html = "<h1>Loan offer for {{customer_full_name}}</h1><p>Principal: {{principal}}</p>"
            template = OfferLetterTemplate(name="Regression Offer Template", description="Synthetic regression template", status="published", assigned_product_id=product.id)
            db.add(template); db.flush()
            db.add(OfferLetterTemplateVersion(template_id=template.id, version=1, content_html=html, content_text="Loan offer for {{customer_full_name}}", content_hash=hashlib.sha256(html.encode()).hexdigest(), status="published", published_at=datetime.now(timezone.utc)))
            db.add(OfferLetterTemplateProduct(template_id=template.id, product_id=product.id, is_default=True))
        email = os.getenv("ATBRIDGE_SUPERADMIN_EMAIL", "myfemi2003@gmail.com").strip().lower()
        password = os.getenv("ATBRIDGE_SUPERADMIN_PASSWORD", "Downloads77@")
        if email and password and not db.scalar(select(User.id).where(User.email == email)):
            db.add(User(email=email, password_hash=hash_password(password), first_name="Regression", last_name="Super Admin", role="super_admin"))
        interest = db.scalar(select(Module).where(Module.module_key == "interest-adjustments"))
        if interest:
            interest.admin_enabled = False
            interest.customer_enabled = False
        # Property and Thrift workflow tests exercise the enabled path. The
        # registry intentionally preserves operator-controlled state, so make
        # that test precondition explicit instead of relying on a developer's
        # local module-management settings.
        for module_key in ("property-financing", "thrift-management"):
            module = db.scalar(select(Module).where(Module.module_key == module_key))
            if module:
                module.admin_enabled = True
                module.customer_enabled = True
                module.operational_status = "enabled"
                module.implementation_status = "operational"
        db.commit()
    yield
    with SessionLocal() as db:
        interest = db.scalar(select(Module).where(Module.module_key == "interest-adjustments"))
        if interest:
            interest.admin_enabled = False
            interest.customer_enabled = False
        for module_key in ("property-financing", "thrift-management"):
            module = db.scalar(select(Module).where(Module.module_key == module_key))
            if module:
                module.admin_enabled = True
                module.customer_enabled = True
                module.operational_status = "enabled"
                module.implementation_status = "operational"
        db.commit()
