"""Shared pytest fixtures."""

import os
import tempfile

os.environ.setdefault("ENVIRONMENT", "testing")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-pytest-only-0123456789")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp(prefix='securescan-tests-')}/test.db")
os.environ.setdefault("SCAN_DNS_RESOLVER", "")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.core.rate_limiter import SlidingWindowRateLimiter  # noqa: E402
from app.database import create_tables  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _database():
    create_tables()
    yield


@pytest.fixture()
def client():
    """TestClient with all rate limiters reset between tests."""
    from app.core.rate_limit_middleware import PathRateLimitMiddleware

    for middleware in app.user_middleware:
        if issubclass(middleware.cls, PathRateLimitMiddleware):
            for _prefix, limiter in middleware.kwargs["rules"]:
                limiter.reset()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def user_credentials():
    return {"email": "scanner@example.com", "password": "sup3rsecret1"}


@pytest.fixture()
def auth_headers(client, user_credentials):
    """Create a user, log in, and return valid Authorization headers."""
    signup = client.post("/api/auth/signup", json=user_credentials)
    assert signup.status_code in (201, 409), signup.text
    login = client.post("/api/auth/login", json=user_credentials)
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}
