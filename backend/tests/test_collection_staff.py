from uuid import uuid4

from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.main import app
from app.models import User
from app.security import hash_password


def csrf(client: TestClient) -> str:
    return client.cookies.get("atbridge_csrf") or ""


def test_collection_responsibility_links_existing_staff_and_is_scoped():
    suffix = uuid4().hex[:8]
    password = "Collection-Atbridge-2026!"
    admin_email = f"collection-admin-{suffix}@example.com"
    staff_email = f"existing-staff-{suffix}@example.com"
    with SessionLocal() as db:
        db.add_all([
            User(email=admin_email, password_hash=hash_password(password), first_name="Collection", last_name="Administrator", role="super_admin"),
            User(email=staff_email, password_hash=hash_password(password), first_name="Existing", last_name="Staff", role="operations_officer"),
        ])
        db.commit()

    with TestClient(app) as client:
        assert client.post("/api/v1/auth/staff/login", json={"email": admin_email, "password": password}).status_code == 200
        eligible = client.get("/api/v1/admin/collections/eligible-staff")
        assert eligible.status_code == 200
        staff = next(item for item in eligible.json() if item["email"] == staff_email)
        linked = client.post(
            "/api/v1/admin/repayments/collection-agents",
            headers={"X-CSRF-Token": csrf(client)},
            json={"user_id": staff["id"], "branch": "Lagos HQ", "authorized_branches": ["Lagos HQ"]},
        )
        assert linked.status_code == 201
        assert linked.json()["email"] == staff_email
        duplicate = client.post(
            "/api/v1/admin/repayments/collection-agents",
            headers={"X-CSRF-Token": csrf(client)},
            json={"user_id": staff["id"]},
        )
        assert duplicate.status_code == 409

        logout = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf(client)})
        assert logout.status_code == 204
        login = client.post("/api/v1/auth/staff/login", json={"email": staff_email, "password": password})
        assert login.status_code == 200
        assert "collections.dashboard.view" in login.json()["permissions"]
        assert client.get("/api/v1/admin/collections/dashboard").status_code == 200
        assert client.get("/api/v1/admin/collections/assigned-customers").status_code == 200
        assert client.get("/api/v1/admin/repayments/dashboard").status_code == 403
