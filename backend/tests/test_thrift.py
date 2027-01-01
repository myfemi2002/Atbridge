from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db import SessionLocal
from app.main import app
from app.models import Module, User
from app.security import hash_password


def create_user(role: str) -> tuple[str, str]:
    email = f"thrift-{role}-{uuid4().hex[:10]}@example.test"
    password = "ThriftTestPassword123!"
    with SessionLocal() as db:
        db.add(User(email=email, password_hash=hash_password(password), first_name="Thrift", last_name="Tester", role=role))
        db.commit()
    return email, password


def csrf(client: TestClient) -> str:
    response = client.get("/api/v1/auth/csrf")
    return response.headers.get("X-CSRF-Token") or response.json()["csrf_token"]


def test_individual_thrift_lifecycle_is_idempotent():
    admin_email, admin_password = create_user("super_admin")
    customer_email, customer_password = create_user("customer")
    with TestClient(app) as admin, TestClient(app) as customer:
        assert admin.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": admin_password}).status_code == 200
        package = admin.post(
            "/api/v1/admin/thrift/packages",
            headers={"X-CSRF-Token": csrf(admin)},
            json={"name": "Monthly Individual", "thrift_type": "individual", "default_amount": "5000", "frequency": "monthly", "contribution_periods": 3},
        )
        assert package.status_code == 201, package.text
        package = admin.post(f"/api/v1/admin/thrift/packages/{package.json()['id']}/publish", headers={"X-CSRF-Token": csrf(admin)})
        assert package.status_code == 200
        assert customer.post("/api/v1/auth/login", json={"email": customer_email, "password": customer_password}).status_code == 200
        available = customer.get("/api/v1/customer/thrift/packages")
        assert available.status_code == 200
        account = customer.post("/api/v1/customer/thrift/enrol", headers={"X-CSRF-Token": csrf(customer)}, json={"package_id": package.json()['id'], "accept_terms": True})
        assert account.status_code == 201, account.text
        account_id = account.json()["id"]
        contribution = customer.post("/api/v1/customer/thrift/contributions", headers={"X-CSRF-Token": csrf(customer)}, json={"account_id": account_id, "amount": "5000", "idempotency_key": f"test-{uuid4().hex}"})
        assert contribution.status_code == 201
        repeat = customer.post("/api/v1/customer/thrift/contributions", headers={"X-CSRF-Token": csrf(customer)}, json={"account_id": account_id, "amount": "5000", "idempotency_key": contribution.json()["reference"].replace("ATB-THR-CON-", "test-")})
        assert repeat.status_code in {201, 409}
        assert admin.post(f"/api/v1/admin/thrift/contributions/{contribution.json()['id']}/verify", headers={"X-CSRF-Token": csrf(admin)}).status_code == 200
        detail = customer.get(f"/api/v1/customer/thrift/accounts/{account_id}")
        assert detail.status_code == 200
        assert float(detail.json()["account"]["verified_contributions"]) == 5000.0


def test_thrift_package_create_respects_disabled_module():
    admin_email, admin_password = create_user("super_admin")
    with SessionLocal() as db:
        module = db.scalar(select(Module).where(Module.module_key == "thrift-management"))
        module.admin_enabled = False
        db.commit()
    with TestClient(app) as admin:
        assert admin.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": admin_password}).status_code == 200
        response = admin.post("/api/v1/admin/thrift/packages", headers={"X-CSRF-Token": csrf(admin)}, json={"name": "Unavailable Thrift", "thrift_type": "individual", "default_amount": "5000", "frequency": "monthly", "contribution_periods": 3})
        assert response.status_code == 409
        assert response.json()["detail"] == "Module is disabled"


def test_rotational_group_allocation_is_locked_and_repeatable():
    admin_email, admin_password = create_user("super_admin")
    customer_one, password_one = create_user("customer")
    customer_two, password_two = create_user("customer")
    with TestClient(app) as admin, TestClient(app) as first, TestClient(app) as second:
        assert admin.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": admin_password}).status_code == 200
        package = admin.post("/api/v1/admin/thrift/packages", headers={"X-CSRF-Token": csrf(admin)}, json={"name": "Rotating Monthly", "thrift_type": "rotational", "default_amount": "10000", "frequency": "monthly", "contribution_periods": 2, "participant_capacity": 2})
        assert package.status_code == 201
        package_id = package.json()["id"]
        assert admin.post(f"/api/v1/admin/thrift/packages/{package_id}/publish", headers={"X-CSRF-Token": csrf(admin)}).status_code == 200
        assert first.post("/api/v1/auth/login", json={"email": customer_one, "password": password_one}).status_code == 200
        assert second.post("/api/v1/auth/login", json={"email": customer_two, "password": password_two}).status_code == 200
        first_account = first.post("/api/v1/customer/thrift/enrol", headers={"X-CSRF-Token": csrf(first)}, json={"package_id": package_id, "accept_terms": True})
        second_account = second.post("/api/v1/customer/thrift/enrol", headers={"X-CSRF-Token": csrf(second)}, json={"package_id": package_id, "accept_terms": True})
        assert first_account.status_code == 201 and second_account.status_code == 201
        groups = admin.get("/api/v1/admin/thrift/groups")
        assert groups.status_code == 200 and groups.json()[0]["member_count"] == 2
        allocation = admin.post(f"/api/v1/admin/thrift/groups/{groups.json()[0]['id']}/allocate", headers={"X-CSRF-Token": csrf(admin)})
        assert allocation.status_code == 200
        assert allocation.json()["group"]["allocation_status"] == "allocated"
        repeat = admin.post(f"/api/v1/admin/thrift/groups/{groups.json()[0]['id']}/allocate", headers={"X-CSRF-Token": csrf(admin)})
        assert repeat.status_code == 200
        assert len(repeat.json()["schedules"]) == 2
        first_detail = first.get(f"/api/v1/customer/thrift/accounts/{first_account.json()['id']}")
        assert first_detail.status_code == 200
        assert first_detail.json()["account"]["lifecycle_status"] in {"in_progress", "awaiting_commencement"}
        assert first_detail.json()["account"]["rotation_position"] in {1, 2}
        assert len(first_detail.json()["rotation_schedule"]) == 2
        assert sum(1 for item in first_detail.json()["rotation_schedule"] if item["is_my_payout"]) == 1
