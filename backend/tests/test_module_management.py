from uuid import uuid4

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import Module, User
from app.security import hash_password


def csrf(client: TestClient) -> str:
    response = client.get("/api/v1/auth/csrf")
    return response.headers.get("X-CSRF-Token") or response.json()["csrf_token"]


def create_staff(role: str) -> tuple[str, str]:
    email = f"module-{role}-{uuid4().hex[:10]}@example.test"
    password = "ModuleTestPassword123!"
    with SessionLocal() as db:
        db.add(User(email=email, password_hash=hash_password(password), first_name="Module", last_name="Tester", role=role))
        db.commit()
    return email, password


def test_module_registry_is_seeded_idempotently_and_super_admin_can_update_with_history():
    admin_email, password = create_staff("super_admin")
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200
        modules = client.get("/api/v1/admin/modules")
        assert modules.status_code == 200
        records = modules.json()
        assert len(records) >= 30
        assert len({item["module_key"] for item in records}) == len(records)
        interest = next(item for item in records if item["module_key"] == "interest-adjustments")
        assert interest["admin_enabled"] is False
        assert interest["implementation_status"] == "operational"
        management = next(item for item in records if item["module_key"] == "module-management")
        assert management["admin_route"] == "/admin/settings/modules/module-management"
        transactions = next(item for item in records if item["module_key"] == "transactions")
        assert transactions["is_protected"] is False
        paused_transactions = client.patch(
            f"/api/v1/admin/modules/{transactions['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"admin_enabled": False, "reason": "Temporarily hide transaction operations", "expected_version": transactions["version"]},
        )
        assert paused_transactions.status_code == 200
        assert paused_transactions.json()["admin_enabled"] is False
        restored_transactions = client.patch(
            f"/api/v1/admin/modules/{transactions['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"admin_enabled": True, "reason": "Restore transaction operations", "expected_version": paused_transactions.json()["version"]},
        )
        assert restored_transactions.status_code == 200

        enabled_interest = client.patch(
            f"/api/v1/admin/modules/{interest['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"admin_enabled": True, "reason": "Enable the existing controlled adjustment workflow", "expected_version": interest["version"]},
        )
        assert enabled_interest.status_code == 200
        assert enabled_interest.json()["admin_enabled"] is True
        disabled_interest = client.patch(
            f"/api/v1/admin/modules/{interest['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"admin_enabled": False, "reason": "Keep the workflow disabled until institution approval", "expected_version": enabled_interest.json()["version"]},
        )
        assert disabled_interest.status_code == 200

        target = next(item for item in records if item["module_key"] == "customer-bills")
        token = csrf(client)
        updated = client.patch(
            f"/api/v1/admin/modules/{target['id']}",
            headers={"X-CSRF-Token": token},
            json={"customer_enabled": False, "reason": "Temporarily pause bill payments for reconciliation", "expected_version": target["version"]},
        )
        assert updated.status_code == 200
        assert updated.json()["customer_enabled"] is False
        history = client.get(f"/api/v1/admin/modules/{target['id']}/history")
        assert history.status_code == 200
        assert history.json()[0]["reason"] == "Temporarily pause bill payments for reconciliation"

        restored = client.patch(
            f"/api/v1/admin/modules/{target['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"customer_enabled": True, "reason": "Reconciliation completed", "expected_version": updated.json()["version"]},
        )
        assert restored.status_code == 200


def test_module_management_rejects_non_super_admin_and_protected_disable():
    admin_email, password = create_staff("administrator")
    super_email, super_password = create_staff("super_admin")
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200
        assert client.get("/api/v1/admin/modules").status_code == 403
        client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf(client)})
        assert client.post("/api/v1/auth/staff/login", json={"email": super_email, "password": super_password}).status_code == 200
        modules = client.get("/api/v1/admin/modules").json()
        target = next(item for item in modules if item["module_key"] == "active-loans")
        blocked = client.patch(
            f"/api/v1/admin/modules/{target['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"operational_status": "disabled", "reason": "Invalid protected-module test", "expected_version": target["version"]},
        )
        assert blocked.status_code == 409


def test_customer_availability_exposes_portal_state():
    email = f"module-customer-{uuid4().hex[:10]}@example.test"
    password = "ModuleCustomerPassword123!"
    with SessionLocal() as db:
        db.add(User(email=email, password_hash=hash_password(password), first_name="Module", last_name="Customer", role="customer"))
        db.commit()
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/login", json={"email": email, "password": password}).status_code == 200
        availability = client.get("/api/v1/modules/availability?portal=customer")
        assert availability.status_code == 200
        assert any(item["module_key"] == "customer-accounts" and item["available"] for item in availability.json())


def test_pausing_new_lending_preserves_servicing_and_child_configuration():
    email, password = create_staff("super_admin")
    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": email, "password": password}).status_code == 200
        modules = client.get("/api/v1/admin/modules").json()
        parent = next(item for item in modules if item["module_key"] == "loan-management")
        applications = next(item for item in modules if item["module_key"] == "loan-applications")

        disabled_child = client.patch(
            f"/api/v1/admin/modules/{applications['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"customer_enabled": False, "reason": "Pause new lending applications", "expected_version": applications["version"]},
        )
        assert disabled_child.status_code == 200
        parent_disabled = client.patch(
            f"/api/v1/admin/modules/{parent['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"operational_status": "disabled", "reason": "Pause new lending while preserving existing obligations", "expected_version": parent["version"]},
        )
        assert parent_disabled.status_code == 200

        availability = {item["module_key"]: item for item in client.get("/api/v1/modules/availability?portal=admin").json()}
        assert availability["loan-applications"]["available"] is False
        assert availability["loan-products"]["available"] is False
        assert availability["active-loans"]["available"] is True
        assert availability["repayments"]["available"] is True

        blocked_direct_api = client.get("/api/v1/admin/loan-applications")
        assert blocked_direct_api.status_code == 409

        parent_enabled = client.patch(
            f"/api/v1/admin/modules/{parent['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"operational_status": "enabled", "reason": "Resume the lending parent", "expected_version": parent_disabled.json()["version"]},
        )
        assert parent_enabled.status_code == 200
        refreshed = {item["module_key"]: item for item in client.get("/api/v1/admin/modules").json()}
        assert refreshed["loan-applications"]["customer_enabled"] is False

        restored = client.patch(
            f"/api/v1/admin/modules/{applications['id']}",
            headers={"X-CSRF-Token": csrf(client)},
            json={"customer_enabled": True, "reason": "Restore new lending configuration after audit", "expected_version": refreshed["loan-applications"]["version"]},
        )
        assert restored.status_code == 200
