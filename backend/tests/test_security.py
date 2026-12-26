"""Security tests: password hashing, JWT tokens, rate limiting, auth API."""

import uuid

import pytest

from app.core.rate_limiter import SlidingWindowRateLimiter
from app.core.security import (
    TokenError,
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_hash_and_verify_roundtrip(self):
        stored = hash_password("correct horse battery staple")
        assert stored.startswith("$argon2id$")
        assert verify_password("correct horse battery staple", stored)

    def test_legacy_pbkdf2_hash_still_verifies_and_is_upgraded(self):
        import hashlib

        from app.core.security import needs_rehash

        salt = "legacy-salt"
        digest = hashlib.pbkdf2_hmac("sha256", b"legacypass1", salt.encode(), 1000).hex()
        legacy = f"pbkdf2$1000${salt}${digest}"
        assert verify_password("legacypass1", legacy)
        assert not verify_password("wrongpass1", legacy)
        assert needs_rehash(legacy) is True
        assert needs_rehash(hash_password("legacypass1")) is False

    def test_wrong_password_fails(self):
        stored = hash_password("secret123")
        assert not verify_password("secret124", stored)

    def test_salts_are_unique(self):
        assert hash_password("same") != hash_password("same")

    def test_malformed_hash_fails_safely(self):
        assert not verify_password("x", "not-a-valid-hash")
        assert not verify_password("x", "md5$deadbeef")

    def test_empty_password_rejected(self):
        with pytest.raises(ValueError):
            hash_password("")


class TestJwtTokens:
    def test_access_token_roundtrip(self):
        token = create_access_token("42")
        payload = decode_access_token(token)
        assert payload["sub"] == "42"
        assert payload["type"] == "access"

    def test_refresh_token_roundtrip(self):
        token = create_refresh_token("42")
        payload = decode_refresh_token(token)
        assert payload["type"] == "refresh"

    def test_refresh_token_cannot_be_used_as_access(self):
        refresh = create_refresh_token("42")
        with pytest.raises(TokenError):
            decode_access_token(refresh)

    def test_garbage_token_rejected(self):
        with pytest.raises(TokenError):
            decode_access_token("not.a.jwt")

    def test_tampered_signature_rejected(self):
        token = create_access_token("42")
        header, body, sig = token.split(".")
        with pytest.raises(TokenError):
            decode_access_token(f"{header}.{body}.tampered-sig")


class TestRateLimiter:
    def test_allows_up_to_limit(self):
        limiter = SlidingWindowRateLimiter(3, 60)
        assert limiter.allow("k") is True
        assert limiter.allow("k") is True
        assert limiter.allow("k") is True
        assert limiter.allow("k") is False

    def test_keys_are_independent(self):
        limiter = SlidingWindowRateLimiter(1, 60)
        assert limiter.allow("a") is True
        assert limiter.allow("b") is True

    def test_window_slides(self):
        limiter = SlidingWindowRateLimiter(1, 10)
        assert limiter.allow("k", now=1000) is True
        assert limiter.allow("k", now=1005) is False
        assert limiter.allow("k", now=1011) is True  # first hit expired

    def test_invalid_configuration_rejected(self):
        with pytest.raises(ValueError):
            SlidingWindowRateLimiter(0, 60)


class TestAuthAPI:
    def test_signup_login_me_flow(self, client):
        credentials = {"email": f"flow-{uuid.uuid4().hex[:8]}@example.com", "password": "sup3rsecret1"}
        r1 = client.post("/api/auth/signup", json=credentials)
        assert r1.status_code == 201, r1.text
        assert r1.json()["email"] == credentials["email"]

        r2 = client.post("/api/auth/login", json=credentials)
        assert r2.status_code == 200
        token = r2.json()["access_token"]
        assert token

        r3 = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r3.status_code == 200
        assert r3.json()["email"] == credentials["email"]

    def test_me_requires_token(self, client):
        assert client.get("/api/auth/me").status_code == 401

    def test_invalid_token_rejected(self, client):
        response = client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"})
        assert response.status_code == 401

    def test_duplicate_signup_conflict(self, client, user_credentials):
        client.post("/api/auth/signup", json=user_credentials)
        response = client.post("/api/auth/signup", json=user_credentials)
        assert response.status_code == 409

    def test_weak_password_rejected(self, client):
        response = client.post("/api/auth/signup", json={"email": "weak@example.com", "password": "short"})
        assert response.status_code == 422

    def test_bad_login_is_uniform_401(self, client):
        client.post("/api/auth/signup", json={"email": "known@example.com", "password": "password123"})
        wrong_password = client.post("/api/auth/login", json={"email": "known@example.com", "password": "wrong-pass-1"})
        unknown_email = client.post("/api/auth/login", json={"email": "ghost@example.com", "password": "whatever1"})
        assert wrong_password.status_code == unknown_email.status_code == 401
        assert wrong_password.json()["detail"] == unknown_email.json()["detail"]

    def test_refresh_flow(self, client, user_credentials):
        client.post("/api/auth/signup", json=user_credentials)
        token_pair = client.post("/api/auth/login", json=user_credentials).json()
        response = client.post("/api/auth/refresh", json={"refresh_token": token_pair["refresh_token"]})
        assert response.status_code == 200
        assert response.json()["access_token"]
