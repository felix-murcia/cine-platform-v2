"""Tests E2E - rutas de usuarios y auth"""
import pytest


@pytest.fixture
def user_payload():
    return {
        "email": "alice@example.com",
        "username": "alice",
        "role": "user",
    }


def test_create_and_list_users(admin_client, user_payload):
    resp = admin_client.post("/api/v1/users", json=user_payload)
    assert resp.status_code == 201, resp.text
    user = resp.json()
    assert user["id"] is not None
    assert user["email"] == "alice@example.com"

    resp = admin_client.get("/api/v1/users")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["username"] == "alice"


def test_get_user_by_email(admin_client, user_payload):
    admin_client.post("/api/v1/users", json=user_payload)

    resp = admin_client.get("/api/v1/users/email/alice@example.com")
    assert resp.status_code == 200
    assert resp.json()["username"] == "alice"

    resp = admin_client.get("/api/v1/users/email/nope@example.com")
    assert resp.status_code == 404


def test_update_user(admin_client, user_payload):
    created = admin_client.post("/api/v1/users", json=user_payload).json()
    user_id = created["id"]

    resp = admin_client.put(
        f"/api/v1/users/{user_id}", json={"username": "alice_updated"}
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["username"] == "alice_updated"


def test_login_url(client):
    resp = client.post("/api/v1/users/auth/login-url")
    assert resp.status_code == 200, resp.text
    assert "authorization_url" in resp.json()
    assert resp.json()["authorization_url"].startswith("http")
