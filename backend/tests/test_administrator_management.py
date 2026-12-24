from uuid import uuid4

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import User
from app.security import hash_password


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies.get("atbridge_csrf") or ""}


def test_super_admin_can_create_filter_and_protect_last_account():
    suffix = uuid4().hex[:10]
    admin_email = f"management-admin-{suffix}@example.com"
    created_email = f"created-admin-{suffix}@example.com"
    password = "Admin-Management-2026!"
    with SessionLocal() as db:
        admin = User(email=admin_email, password_hash=hash_password(password), first_name="System", last_name="Administrator", role="super_admin")
        db.add(admin)
        db.commit()
        admin_id = admin.id

    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200
        roles = client.get("/api/v1/admin/roles")
        assert roles.status_code == 200
        administrator_role = next(item for item in roles.json() if item["code"] == "administrator")
        created = client.post(
            "/api/v1/admin/administrators",
            headers=csrf(client),
            json={"full_name": "Created Administrator", "phone": "+2348012345678", "email": created_email, "password": "Created-Admin-2026!", "role_ids": [administrator_role["id"]], "branch": "Lagos HQ"},
        )
        assert created.status_code == 201
        assert created.json()["user"]["email"] == created_email
        assert created.json()["roles"][0]["code"] == "administrator"

        duplicate = client.post(
            "/api/v1/admin/administrators",
            headers=csrf(client),
            json={"full_name": "Duplicate Administrator", "phone": "+2348012345679", "email": created_email, "password": "Created-Admin-2026!", "role_ids": []},
        )
        assert duplicate.status_code == 409

        directory = client.get("/api/v1/admin/administrators", params={"q": created_email, "branch": "Lagos HQ"})
        assert directory.status_code == 200
        assert directory.json()["total"] == 1
        assert directory.json()["stats"]["active"] >= 2

        last_super_admin = client.patch(
            f"/api/v1/admin/users/{admin_id}/status",
            headers=csrf(client),
            json={"is_active": False, "reason": "Temporary access review"},
        )
        assert last_super_admin.status_code == 409
