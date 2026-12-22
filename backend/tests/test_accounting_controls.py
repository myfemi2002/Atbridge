from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings
from app.db import SessionLocal
from app.main import app
from app.models import User
from app.security import hash_password


def test_accounting_readiness_and_integrity_are_exposed_without_claiming_readiness():
    email = f"audit-{uuid4().hex[:10]}@example.com"
    password = "Audit-Atbridge-2026!"
    with SessionLocal() as db:
        db.add(User(email=email, password_hash=hash_password(password), first_name="Audit", last_name="Officer", role="super_admin"))
        db.commit()

    with TestClient(app) as client:
        login = client.post("/api/v1/auth/staff/login", json={"email": email, "password": password})
        assert login.status_code == 200
        readiness = client.get("/api/v1/admin/accounting/readiness")
        integrity = client.get("/api/v1/admin/accounting/integrity")
        trial_balance = client.get("/api/v1/admin/accounting/trial-balance")

    assert readiness.status_code == 200
    assert readiness.json()["ready"] is False
    assert readiness.json()["blocking_count"] > 0
    assert integrity.status_code == 200
    assert "correction_policy" in integrity.json()
    assert trial_balance.status_code == 200
    assert trial_balance.json()["opening_balances_available"] is False
    assert trial_balance.json()["total_debit"] == trial_balance.json()["total_credit"]


def test_production_settings_reject_insecure_defaults():
    with pytest.raises(ValidationError):
        Settings(app_env="production", database_url="postgresql+psycopg://user:pass@localhost/db", allow_sqlite_smoke=False, cookie_secure=False, field_encryption_key="configured")
