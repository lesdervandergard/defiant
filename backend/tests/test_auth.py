import pytest
from conftest import PASSWORD, login

from app.security.passwords import validate_password_strength


def test_register_creates_least_privileged_user(client):
    r = client.post(
        "/api/auth/register",
        json={"email": "new@example.com", "full_name": "New Person", "password": PASSWORD, "role": "admin"},
    )
    assert r.status_code == 201
    assert r.json()["role"] == "user"


def test_register_rejects_weak_password_and_duplicate(client):
    weak = client.post(
        "/api/auth/register",
        json={"email": "a@example.com", "full_name": "Aa Bb", "password": "short"},
    )
    assert weak.status_code == 422
    dup = client.post(
        "/api/auth/register",
        json={"email": "ADMIN@example.com", "full_name": "Dup", "password": PASSWORD},
    )
    assert dup.status_code == 409


def test_login_logout_revokes_token(client):
    h = login(client, "doc@example.com")
    assert client.get("/api/auth/me", headers=h).status_code == 200
    assert client.post("/api/auth/logout", headers=h).status_code == 204
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_requires_authentication(client):
    assert client.get("/api/patients").status_code == 401
    assert client.get("/api/patients", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_account_lockout_after_failed_attempts(client):
    for _ in range(5):
        r = client.post("/api/auth/login", json={"email": "user@example.com", "password": "wrong"})
        assert r.status_code == 401
    r = client.post("/api/auth/login", json={"email": "user@example.com", "password": PASSWORD})
    assert r.status_code == 423


def test_role_based_access(client, admin, doc, user):
    assert client.get("/api/users", headers=admin).status_code == 200
    assert client.get("/api/users", headers=doc).status_code == 403
    assert client.get("/api/audit-logs", headers=user).status_code == 403
    assert client.get("/api/reports/analytics", headers=user).status_code == 403
    assert client.get("/api/reports/analytics", headers=doc).status_code == 200


def test_admin_can_change_role_but_not_self_demote(client, admin):
    users = client.get("/api/users", headers=admin).json()
    uid = next(u["id"] for u in users if u["email"] == "user@example.com")
    r = client.patch(f"/api/users/{uid}", json={"role": "provider"}, headers=admin)
    assert r.json()["role"] == "provider"
    me = client.get("/api/auth/me", headers=admin).json()
    assert client.patch(f"/api/users/{me['id']}", json={"role": "user"}, headers=admin).status_code == 400


def test_deactivated_user_token_rejected(client, admin, user):
    users = client.get("/api/users", headers=admin).json()
    uid = next(u["id"] for u in users if u["email"] == "user@example.com")
    client.patch(f"/api/users/{uid}", json={"is_active": False}, headers=admin)
    assert client.get("/api/auth/me", headers=user).status_code == 401


NEW_PASSWORD = PASSWORD + "x"


def test_profile_password_change_requires_current(client, user):
    r = client.patch("/api/auth/me", json={"password": NEW_PASSWORD, "current_password": "nope"}, headers=user)
    assert r.status_code == 400
    r = client.patch("/api/auth/me", json={"password": NEW_PASSWORD, "current_password": PASSWORD}, headers=user)
    assert r.status_code == 200


@pytest.mark.parametrize("pw", ["alllowercase1!", "ALLUPPERCASE1!", "NoDigits!!!!", "NoSymbol1234"])
def test_password_policy_rejects(pw):
    with pytest.raises(ValueError):
        validate_password_strength(pw)
