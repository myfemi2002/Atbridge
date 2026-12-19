import os
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


def _csrf(client: TestClient) -> str:
    return client.cookies.get("atbridge_csrf") or ""


def test_multiple_published_templates_can_share_a_product_and_keep_one_default():
    suffix = uuid4().hex[:8]
    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/staff/login",
            json={
                "email": os.getenv("ATBRIDGE_SUPERADMIN_EMAIL", "myfemi2003@gmail.com"),
                "password": os.getenv("ATBRIDGE_SUPERADMIN_PASSWORD", "Downloads77@"),
            },
        )
        assert login.status_code == 200
        product = client.get("/api/v1/admin/loan-products").json()[0]
        headers = {"X-CSRF-Token": _csrf(client)}
        base = {
            "description": "Reusable template regression test",
            "assigned_product_ids": [product["id"]],
            "default_product_ids": [product["id"]],
            "content_html": "<h1>Offer for {{customer_full_name}}</h1>",
        }
        first = client.post("/api/v1/admin/offer-letter-templates", headers=headers, json={**base, "name": f"Multi A {suffix}"})
        second = client.post("/api/v1/admin/offer-letter-templates", headers=headers, json={**base, "name": f"Multi B {suffix}", "default_product_ids": []})
        assert first.status_code == 201
        assert second.status_code == 201
        first_id = first.json()["id"]
        second_id = second.json()["id"]
        assert client.post(f"/api/v1/admin/offer-letter-templates/{first_id}/publish", headers=headers, json={}).status_code == 200
        assert client.post(f"/api/v1/admin/offer-letter-templates/{second_id}/publish", headers=headers, json={}).status_code == 200

        templates = client.get("/api/v1/admin/offer-letter-templates").json()
        selected = [item for item in templates if item["id"] in {first_id, second_id}]
        assert len(selected) == 2
        assert all(item["status"] == "published" for item in selected)
        assert sum(item["assigned_products"][0]["is_default"] for item in selected) == 1

        for template_id in (first_id, second_id):
            client.post(f"/api/v1/admin/offer-letter-templates/{template_id}/archive", headers=headers, json={})
