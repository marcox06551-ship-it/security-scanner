"""Phase 1 auth tests: Argon2id hashing, registration, login, logout, invalid auth."""

import uuid

from app.core.security import verify_password
from app.models import User


def _new_credentials() -> dict[str, str]:
    return {"email": f"phase1-{uuid.uuid4().hex[:10]}@example.com", "password": "Str0ngPassw0rd"}


class TestRegistration:
    def test_register_creates_user_with_argon2id_hash(self, client):
        creds = _new_credentials()
        response = client.post("/api/auth/signup", json={**creds, "full_name": "Phase One"})
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["email"] == creds["email"]
        assert "hashed_password" not in body

        from app.database import SessionLocal

        db = SessionLocal()
        try:
            user = db.query(User).filter(User.email == creds["email"]).one()
            assert user.hashed_password.startswith("$argon2id$")
            assert user.hashed_password != creds["password"]
            assert verify_password(creds["password"], user.hashed_password)
        finally:
            db.close()

    def test_register_rejects_invalid_email_and_weak_password(self, client):
        bad_email = client.post("/api/auth/signup", json={"email": "not-an-email", "password": "Str0ngPassw0rd"})
        assert bad_email.status_code == 422
        assert "detail" in bad_email.json()
        weak = client.post("/api/auth/signup", json={"email": "weak-phase1@example.com", "password": "short"})
        assert weak.status_code == 422


class TestLoginLogout:
    def test_login_and_authenticated_endpoint(self, client):
        creds = _new_credentials()
        assert client.post("/api/auth/signup", json=creds).status_code == 201
        login = client.post("/api/auth/login", json=creds)
        assert login.status_code == 200
        tokens = login.json()
        assert tokens["access_token"] and tokens["refresh_token"]

        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
        assert me.status_code == 200
        assert me.json()["email"] == creds["email"]

    def test_invalid_credentials_rejected(self, client):
        creds = _new_credentials()
        client.post("/api/auth/signup", json=creds)
        assert client.post("/api/auth/login", json={**creds, "password": "Wr0ngPassword"}).status_code == 401
        assert client.post("/api/auth/login", json={"email": "nobody-phase1@example.com", "password": "Wh4teverPass"}).status_code == 401

    def test_logout_revokes_access_and_refresh_tokens(self, client):
        creds = _new_credentials()
        client.post("/api/auth/signup", json=creds)
        tokens = client.post("/api/auth/login", json=creds).json()
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}

        logout = client.post("/api/auth/logout", json={"refresh_token": tokens["refresh_token"]}, headers=headers)
        assert logout.status_code == 204, logout.text

        # Access token no longer works.
        assert client.get("/api/auth/me", headers=headers).status_code == 401
        # Refresh token no longer works.
        refreshed = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
        assert refreshed.status_code == 401

    def test_logout_requires_authentication(self, client):
        assert client.post("/api/auth/logout", json={}).status_code == 401

    def test_user_endpoints_require_authentication(self, client):
        assert client.get("/api/auth/me").status_code == 401
        assert client.get("/api/targets").status_code == 401
        assert client.get("/api/dashboard/stats").status_code == 401
        assert client.get("/api/audit-logs").status_code == 401
